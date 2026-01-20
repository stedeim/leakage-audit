import { jsPDF } from 'jspdf';
import prisma from '@/lib/prisma';

export interface DisputePacketOptions {
  findingIds?: string[];
  vendorId?: string;
  organizationId: string;
  includeAllFindings?: boolean;
}

export class PDFService {
  /**
   * Generate a dispute packet PDF
   */
  static async generateDisputePacket(
    options: DisputePacketOptions
  ): Promise<Buffer> {
    const doc = new jsPDF();
    let yPosition = 20;

    // Header
    doc.setFontSize(22);
    doc.text('Vendor Audit Dispute Packet', 20, yPosition);
    yPosition += 15;

    doc.setFontSize(10);
    doc.text(`Generated: ${new Date().toLocaleDateString()}`, 20, yPosition);
    yPosition += 10;

    // Get findings
    const findings = await this.getFindingsForPacket(options);

    if (findings.length === 0) {
      doc.setFontSize(12);
      doc.text('No findings to report.', 20, yPosition);
      return Buffer.from(doc.output('arraybuffer'));
    }

    // Group findings by vendor
    const findingsByVendor = new Map<string, typeof findings>();
    findings.forEach((finding) => {
      const vendorName = finding.invoices[0]?.vendor.name || 'Unknown Vendor';
      if (!findingsByVendor.has(vendorName)) {
        findingsByVendor.set(vendorName, []);
      }
      findingsByVendor.get(vendorName)!.push(finding);
    });

    // Generate packet for each vendor
    for (const [vendorName, vendorFindings] of findingsByVendor) {
      // Vendor header
      doc.setFontSize(16);
      doc.text(vendorName, 20, yPosition);
      yPosition += 10;

      // Summary statistics
      const totalAmount = vendorFindings.reduce(
        (sum, f) => sum + f.dollarAmount,
        0
      );
      const totalAnnualized = vendorFindings.reduce(
        (sum, f) => sum + (f.annualizedAmount || 0),
        0
      );

      doc.setFontSize(11);
      doc.text(`Total Findings: ${vendorFindings.length}`, 20, yPosition);
      yPosition += 6;
      doc.text(`Total Amount: $${totalAmount.toFixed(2)}`, 20, yPosition);
      yPosition += 6;
      doc.text(
        `Annualized Impact: $${totalAnnualized.toFixed(2)}`,
        20,
        yPosition
      );
      yPosition += 12;

      // Individual findings
      for (let i = 0; i < vendorFindings.length; i++) {
        const finding = vendorFindings[i];

        // Check if we need a new page
        if (yPosition > 250) {
          doc.addPage();
          yPosition = 20;
        }

        // Finding header
        doc.setFontSize(13);
        doc.setFont(undefined, 'bold');
        doc.text(`Finding ${i + 1}: ${finding.title}`, 20, yPosition);
        doc.setFont(undefined, 'normal');
        yPosition += 8;

        // Finding details
        doc.setFontSize(10);
        doc.text(`Type: ${finding.type}`, 25, yPosition);
        yPosition += 5;
        doc.text(`Severity: ${finding.severity}`, 25, yPosition);
        yPosition += 5;
        doc.text(`Confidence: ${finding.confidenceScore}%`, 25, yPosition);
        yPosition += 5;
        doc.text(`Amount: $${finding.dollarAmount.toFixed(2)}`, 25, yPosition);
        yPosition += 5;
        
        if (finding.isRecurring && finding.annualizedAmount) {
          doc.text(`Annualized: $${finding.annualizedAmount.toFixed(2)}`, 25, yPosition);
          yPosition += 5;
        }
        yPosition += 3;

        // Description
        const descLines = doc.splitTextToSize(finding.description, 160);
        doc.text(descLines, 25, yPosition);
        yPosition += descLines.length * 5 + 3;

        // Calculation details
        if (finding.calculationDetails) {
          doc.setFont(undefined, 'bold');
          doc.text('Calculation:', 25, yPosition);
          doc.setFont(undefined, 'normal');
          yPosition += 5;

          const details = finding.calculationDetails as Record<string, any>;
          for (const [key, value] of Object.entries(details)) {
            if (yPosition > 270) {
              doc.addPage();
              yPosition = 20;
            }

            const displayKey = key
              .replace(/([A-Z])/g, ' $1')
              .replace(/^./, (str) => str.toUpperCase());
            const displayValue =
              typeof value === 'number' ? value.toFixed(2) : String(value);
            doc.text(`  ${displayKey}: ${displayValue}`, 30, yPosition);
            yPosition += 5;
          }
          yPosition += 3;
        }

        // Referenced invoices
        if (finding.invoices.length > 0) {
          doc.setFont(undefined, 'bold');
          doc.text('Referenced Invoices:', 25, yPosition);
          doc.setFont(undefined, 'normal');
          yPosition += 5;

          finding.invoices.forEach((invoice) => {
            doc.text(
              `  ${invoice.invoiceNumber} - ${invoice.invoiceDate.toLocaleDateString()} - $${invoice.totalAmount.toFixed(2)}`,
              30,
              yPosition
            );
            yPosition += 5;
          });
          yPosition += 3;
        }

        // Referenced contracts
        if (finding.contracts.length > 0) {
          doc.setFont(undefined, 'bold');
          doc.text('Referenced Contracts:', 25, yPosition);
          doc.setFont(undefined, 'normal');
          yPosition += 5;

          finding.contracts.forEach((contract) => {
            doc.text(
              `  ${contract.contractNumber || 'N/A'} - ${contract.serviceCategory}`,
              30,
              yPosition
            );
            yPosition += 5;
          });
          yPosition += 3;
        }

        // Contract clauses
        if (finding.clauses.length > 0) {
          doc.setFont(undefined, 'bold');
          doc.text('Contract Clause Excerpts:', 25, yPosition);
          doc.setFont(undefined, 'normal');
          yPosition += 5;

          finding.clauses.forEach((clause) => {
            if (yPosition > 250) {
              doc.addPage();
              yPosition = 20;
            }

            doc.setFontSize(9);
            const clauseText = `  [${clause.clauseNumber || 'N/A'}] ${clause.title || ''}: ${clause.content.substring(0, 200)}${clause.content.length > 200 ? '...' : ''}`;
            const clauseLines = doc.splitTextToSize(clauseText, 160);
            doc.text(clauseLines, 30, yPosition);
            yPosition += clauseLines.length * 4 + 3;
            doc.setFontSize(10);
          });
          yPosition += 3;
        }

        // Recommended action
        doc.setFont(undefined, 'bold');
        doc.text('Recommended Action:', 25, yPosition);
        doc.setFont(undefined, 'normal');
        yPosition += 5;
        const actionLines = doc.splitTextToSize(
          finding.recommendedAction,
          160
        );
        doc.text(actionLines, 30, yPosition);
        yPosition += actionLines.length * 5 + 8;

        // Separator
        doc.setDrawColor(200, 200, 200);
        doc.line(20, yPosition, 190, yPosition);
        yPosition += 8;
      }

      // Next vendor on new page if not last
      if (
        Array.from(findingsByVendor.keys()).indexOf(vendorName) <
        findingsByVendor.size - 1
      ) {
        doc.addPage();
        yPosition = 20;
      }
    }

    // Footer on last page
    const pageCount = doc.internal.pages.length - 1;
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.text(
        `Page ${i} of ${pageCount}`,
        105,
        290,
        { align: 'center' }
      );
      doc.text(
        'Confidential - For Internal Use Only',
        105,
        285,
        { align: 'center' }
      );
    }

    return Buffer.from(doc.output('arraybuffer'));
  }

  /**
   * Get findings for dispute packet
   */
  private static async getFindingsForPacket(
    options: DisputePacketOptions
  ): Promise<any[]> {
    const where: any = {
      organizationId: options.organizationId,
    };

    if (options.findingIds && options.findingIds.length > 0) {
      where.id = { in: options.findingIds };
    }

    if (options.vendorId) {
      where.invoices = {
        some: {
          invoice: {
            vendorId: options.vendorId,
          },
        },
      };
    }

    if (!options.includeAllFindings) {
      where.status = { in: ['New', 'UnderReview', 'ClientApproved'] };
    }

    return await prisma.finding.findMany({
      where,
      include: {
        invoices: {
          include: {
            invoice: {
              include: {
                vendor: true,
              },
            },
          },
        },
        contracts: {
          include: {
            contract: true,
          },
        },
        clauses: {
          include: {
            clause: true,
          },
        },
        lineItems: {
          include: {
            lineItem: true,
          },
        },
      },
      orderBy: {
        dollarAmount: 'desc',
      },
    });
  }

  /**
   * Generate monthly portfolio report
   */
  static async generatePortfolioReport(
    organizationId: string,
    month: Date
  ): Promise<Buffer> {
    const doc = new jsPDF();
    let yPosition = 20;

    // Header
    doc.setFontSize(22);
    doc.text('Monthly Audit Report', 20, yPosition);
    yPosition += 10;

    doc.setFontSize(12);
    doc.text(
      `Period: ${month.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}`,
      20,
      yPosition
    );
    yPosition += 15;

    // Get summary data
    const findings = await prisma.finding.findMany({
      where: {
        organizationId,
        createdAt: {
          gte: new Date(month.getFullYear(), month.getMonth(), 1),
          lt: new Date(month.getFullYear(), month.getMonth() + 1, 1),
        },
      },
      include: {
        invoices: {
          include: {
            invoice: {
              include: {
                vendor: true,
              },
            },
          },
        },
      },
    });

    const approvedFindings = findings.filter(
      (f) => f.status === 'ClientApproved'
    );

    const totalSavings = approvedFindings.reduce(
      (sum, f) => sum + f.dollarAmount,
      0
    );
    const annualizedSavings = approvedFindings.reduce(
      (sum, f) => sum + (f.annualizedAmount || 0),
      0
    );

    // Summary
    doc.setFontSize(14);
    doc.setFont(undefined, 'bold');
    doc.text('Executive Summary', 20, yPosition);
    doc.setFont(undefined, 'normal');
    yPosition += 10;

    doc.setFontSize(11);
    doc.text(`Total Findings: ${findings.length}`, 25, yPosition);
    yPosition += 6;
    doc.text(`Verified Savings: ${approvedFindings.length}`, 25, yPosition);
    yPosition += 6;
    doc.text(`Total Verified Amount: $${totalSavings.toFixed(2)}`, 25, yPosition);
    yPosition += 6;
    doc.text(
      `Annualized Savings: $${annualizedSavings.toFixed(2)}`,
      25,
      yPosition
    );
    yPosition += 15;

    // Findings by type
    const findingsByType = new Map<string, number>();
    findings.forEach((f) => {
      findingsByType.set(f.type, (findingsByType.get(f.type) || 0) + 1);
    });

    doc.setFontSize(14);
    doc.setFont(undefined, 'bold');
    doc.text('Findings by Type', 20, yPosition);
    doc.setFont(undefined, 'normal');
    yPosition += 10;

    doc.setFontSize(11);
    for (const [type, count] of findingsByType) {
      doc.text(`  ${type}: ${count}`, 25, yPosition);
      yPosition += 6;
    }
    yPosition += 10;

    // Top vendors by impact
    const vendorImpact = new Map<string, { name: string; amount: number }>();
    findings.forEach((f) => {
      if (f.invoices.length > 0) {
        const vendorName = f.invoices[0].invoice.vendor.name;
        const current = vendorImpact.get(vendorName) || { name: vendorName, amount: 0 };
        current.amount += f.dollarAmount;
        vendorImpact.set(vendorName, current);
      }
    });

    const topVendors = Array.from(vendorImpact.values())
      .sort((a, b) => b.amount - a.amount)
      .slice(0, 10);

    doc.setFontSize(14);
    doc.setFont(undefined, 'bold');
    doc.text('Top Vendors by Impact', 20, yPosition);
    doc.setFont(undefined, 'normal');
    yPosition += 10;

    doc.setFontSize(11);
    topVendors.forEach((vendor, index) => {
      if (yPosition > 270) {
        doc.addPage();
        yPosition = 20;
      }
      doc.text(
        `${index + 1}. ${vendor.name}: $${vendor.amount.toFixed(2)}`,
        25,
        yPosition
      );
      yPosition += 6;
    });

    return Buffer.from(doc.output('arraybuffer'));
  }
}
