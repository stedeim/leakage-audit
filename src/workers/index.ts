import { Queue, Worker, Job } from 'bullmq';
import IORedis from 'ioredis';
import prisma from '@/lib/prisma';
import { StorageService } from '@/services/storage.service';
import { OCRService } from '@/services/ocr.service';
import { AuditEngine } from '@/services/audit.service';

const connection = new IORedis({
  host: process.env.REDIS_HOST || 'localhost',
  port: parseInt(process.env.REDIS_PORT || '6379'),
  password: process.env.REDIS_PASSWORD || undefined,
  maxRetriesPerRequest: null,
});

// Queue definitions
export const ocrQueue = new Queue('ocr', { connection });
export const auditQueue = new Queue('audit', { connection });

// Job processors
const ocrWorker = new Worker(
  'ocr',
  async (job: Job) => {
    const { jobId, entityType, entityId, fileKey } = job.data;

    try {
      // Update job status
      await prisma.job.update({
        where: { id: jobId },
        data: {
          status: 'Processing',
          startedAt: new Date(),
          progress: 0,
        },
      });

      // Download file from S3
      const fileBuffer = await StorageService.getFile(fileKey);

      // Determine mime type from file extension
      const ext = fileKey.split('.').pop()?.toLowerCase();
      const mimeType =
        ext === 'pdf'
          ? 'application/pdf'
          : ext === 'jpg' || ext === 'jpeg'
          ? 'image/jpeg'
          : ext === 'png'
          ? 'image/png'
          : 'application/octet-stream';

      await prisma.job.update({
        where: { id: jobId },
        data: { progress: 30 },
      });

      // Extract text
      const extracted = await OCRService.extractText(fileBuffer, mimeType);

      await prisma.job.update({
        where: { id: jobId },
        data: { progress: 70 },
      });

      // Process based on entity type
      if (entityType === 'Invoice') {
        // Parse invoice structure
        const parsed = OCRService.parseInvoiceText(extracted.text);

        // Update invoice
        await prisma.invoice.update({
          where: { id: entityId },
          data: {
            extractedText: extracted.text,
            processingStatus: 'Completed',
            processedAt: new Date(),
          },
        });

        // Create line items if parsed
        if (parsed.lineItems && parsed.lineItems.length > 0) {
          for (let i = 0; i < parsed.lineItems.length; i++) {
            const item = parsed.lineItems[i];
            await prisma.invoiceLineItem.create({
              data: {
                invoiceId: entityId,
                lineNumber: i + 1,
                description: item.description,
                quantity: item.quantity || 1,
                unit: 'unit',
                unitRate: item.unitRate || 0,
                lineAmount: item.amount || 0,
              },
            });
          }
        }

        // Trigger audit
        const invoice = await prisma.invoice.findUnique({
          where: { id: entityId },
          select: { organizationId: true },
        });

        if (invoice) {
          await auditQueue.add('audit', {
            organizationId: invoice.organizationId,
            invoiceId: entityId,
          });
        }
      } else if (entityType === 'Contract') {
        // Parse contract clauses
        const clauses = OCRService.parseContractClauses(extracted.text);

        // Update contract
        await prisma.contract.update({
          where: { id: entityId },
          data: {
            extractedText: extracted.text,
          },
        });

        // Create clauses
        for (const clause of clauses) {
          await prisma.contractClause.create({
            data: {
              contractId: entityId,
              clauseNumber: clause.clauseNumber,
              clauseType: clause.type || 'General',
              content: clause.content,
            },
          });
        }
      }

      // Complete job
      await prisma.job.update({
        where: { id: jobId },
        data: {
          status: 'Completed',
          progress: 100,
          completedAt: new Date(),
          result: {
            textLength: extracted.text.length,
            confidence: extracted.confidence,
            pageCount: extracted.pageCount,
          },
        },
      });

      return { success: true };
    } catch (error: any) {
      console.error('OCR job failed:', error);

      await prisma.job.update({
        where: { id: jobId },
        data: {
          status: 'Failed',
          error: error.message,
          completedAt: new Date(),
        },
      });

      if (entityType === 'Invoice') {
        await prisma.invoice.update({
          where: { id: entityId },
          data: {
            processingStatus: 'Failed',
          },
        });
      }

      throw error;
    }
  },
  { connection }
);

const auditWorker = new Worker(
  'audit',
  async (job: Job) => {
    const { organizationId, invoiceId, contractId } = job.data;

    try {
      console.log('Running audit:', { organizationId, invoiceId, contractId });

      const engine = new AuditEngine();
      const findings = await engine.runFullAudit({
        organizationId,
        invoiceId,
        contractId,
      });

      console.log(`Found ${findings.length} findings`);

      // Save findings to database
      for (const finding of findings) {
        // Generate finding number
        const count = await prisma.finding.count({
          where: { organizationId },
        });
        const findingNumber = `LA-${new Date().getFullYear()}-${String(count + 1).padStart(4, '0')}`;

        const created = await prisma.finding.create({
          data: {
            organizationId,
            findingNumber,
            type: finding.type,
            severity: finding.severity,
            status: 'New',
            title: finding.title,
            description: finding.description,
            dollarAmount: finding.dollarAmount,
            isRecurring: finding.isRecurring,
            annualizedAmount: finding.annualizedAmount,
            confidenceScore: finding.confidenceScore,
            recommendedAction: finding.recommendedAction,
            calculationDetails: finding.calculationDetails,
          },
        });

        // Link invoices
        for (const invoiceId of finding.invoiceIds) {
          await prisma.findingInvoice.create({
            data: {
              findingId: created.id,
              invoiceId,
            },
          });
        }

        // Link contracts
        for (const contractId of finding.contractIds) {
          await prisma.findingContract.create({
            data: {
              findingId: created.id,
              contractId,
            },
          });
        }

        // Link clauses
        for (const clauseId of finding.clauseIds) {
          await prisma.findingClause.create({
            data: {
              findingId: created.id,
              clauseId,
            },
          });
        }

        // Link line items
        for (const lineItemId of finding.lineItemIds) {
          await prisma.findingLineItem.create({
            data: {
              findingId: created.id,
              lineItemId,
            },
          });
        }

        console.log(`Created finding: ${findingNumber}`);
      }

      return { success: true, findingsCount: findings.length };
    } catch (error: any) {
      console.error('Audit job failed:', error);
      throw error;
    }
  },
  { connection }
);

// Error handlers
ocrWorker.on('failed', (job, err) => {
  console.error(`OCR job ${job?.id} failed:`, err);
});

auditWorker.on('failed', (job, err) => {
  console.error(`Audit job ${job?.id} failed:`, err);
});

console.log('Workers started');

// Graceful shutdown
process.on('SIGTERM', async () => {
  await ocrWorker.close();
  await auditWorker.close();
  await connection.quit();
  process.exit(0);
});
