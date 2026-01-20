import prisma from '@/lib/prisma';
import natural from 'natural';

const tokenizer = new natural.WordTokenizer();
const TfIdf = natural.TfIdf;

export interface AuditContext {
  organizationId: string;
  invoiceId?: string;
  contractId?: string;
}

export interface Finding {
  type: string;
  severity: string;
  title: string;
  description: string;
  dollarAmount: number;
  isRecurring: boolean;
  annualizedAmount?: number;
  confidenceScore: number;
  recommendedAction: string;
  calculationDetails: any;
  invoiceIds: string[];
  contractIds: string[];
  clauseIds: string[];
  lineItemIds: string[];
}

export class AuditEngine {
  private readonly RATE_TOLERANCE_PERCENT = parseFloat(
    process.env.RATE_TOLERANCE_PERCENT || '1'
  );
  private readonly RATE_TOLERANCE_AMOUNT = parseFloat(
    process.env.RATE_TOLERANCE_AMOUNT || '5'
  );
  private readonly DUPLICATE_THRESHOLD = parseFloat(
    process.env.DUPLICATE_THRESHOLD || '0.85'
  );

  /**
   * Run all audit rules for an organization
   */
  async runFullAudit(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    console.log('Running full audit for organization:', context.organizationId);

    // Run all audit types
    findings.push(...(await this.detectRateMismatches(context)));
    findings.push(...(await this.detectUnauthorizedEscalation(context)));
    findings.push(...(await this.detectDuplicateInvoices(context)));
    findings.push(...(await this.detectFrequencyNonCompliance(context)));
    findings.push(...(await this.detectEmergencyMisclassification(context)));
    findings.push(...(await this.detectRenewalRisks(context)));

    return findings;
  }

  /**
   * 1. Detect rate mismatches
   */
  async detectRateMismatches(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    // Get invoices with line items
    const invoices = await prisma.invoice.findMany({
      where: {
        organizationId: context.organizationId,
        ...(context.invoiceId && { id: context.invoiceId }),
        status: 'Pending',
      },
      include: {
        lineItems: {
          include: {
            property: true,
          },
        },
        vendor: {
          include: {
            contracts: {
              where: {
                status: 'Active',
              },
              include: {
                rateTables: true,
                clauses: {
                  where: {
                    clauseType: 'Rate',
                  },
                },
                properties: {
                  include: {
                    property: true,
                  },
                },
              },
            },
          },
        },
      },
    });

    for (const invoice of invoices) {
      for (const lineItem of invoice.lineItems) {
        // Find matching contract and rate
        const matchingContract = invoice.vendor.contracts.find((contract) => {
          // Check if contract covers this property
          if (lineItem.propertyId) {
            const hasProperty = contract.properties.some(
              (cp) => cp.propertyId === lineItem.propertyId
            );
            if (!hasProperty) return false;
          }

          // Check if contract is effective for invoice date
          const invoiceDate = invoice.invoiceDate;
          if (invoiceDate < contract.effectiveDate) return false;
          if (contract.expirationDate && invoiceDate > contract.expirationDate) {
            return false;
          }

          return true;
        });

        if (!matchingContract) continue;

        // Find matching rate in rate table
        const matchingRate = matchingContract.rateTables.find((rate) => {
          // Match by unit
          if (rate.unit.toLowerCase() !== lineItem.unit?.toLowerCase()) {
            return false;
          }

          // Check if description is similar
          const similarity = this.calculateStringSimilarity(
            rate.serviceDescription,
            lineItem.description
          );

          return similarity > 0.6;
        });

        if (!matchingRate) continue;

        // Calculate expected charge
        const expectedAmount = lineItem.quantity * matchingRate.rateAmount;
        const actualAmount = lineItem.lineAmount;
        const variance = actualAmount - expectedAmount;
        const variancePercent = (variance / expectedAmount) * 100;

        // Check if outside tolerance
        if (
          Math.abs(variancePercent) > this.RATE_TOLERANCE_PERCENT &&
          Math.abs(variance) > this.RATE_TOLERANCE_AMOUNT
        ) {
          const severity = Math.abs(variance) > 500 ? 'High' : 'Medium';
          const confidence = matchingRate ? 90 : 70;

          findings.push({
            type: 'RateMismatch',
            severity,
            title: `Rate mismatch: $${Math.abs(variance).toFixed(2)} ${variance > 0 ? 'overcharge' : 'undercharge'}`,
            description: `Invoice line item charged at $${lineItem.unitRate} per ${lineItem.unit}, but contract rate is $${matchingRate.rateAmount} per ${matchingRate.unit}. Variance: ${variancePercent > 0 ? '+' : ''}${variancePercent.toFixed(2)}%`,
            dollarAmount: variance,
            isRecurring: true,
            annualizedAmount: variance * 12, // Simplified annualization
            confidenceScore: confidence,
            recommendedAction: variance > 0 ? 'Request credit for overcharge' : 'Notify vendor of undercharge',
            calculationDetails: {
              contractRate: matchingRate.rateAmount,
              billedRate: lineItem.unitRate,
              quantity: lineItem.quantity,
              expected: expectedAmount,
              actual: actualAmount,
              variance: variance,
              variancePercent: variancePercent,
            },
            invoiceIds: [invoice.id],
            contractIds: [matchingContract.id],
            clauseIds: matchingContract.clauses.map((c) => c.id),
            lineItemIds: [lineItem.id],
          });
        }
      }
    }

    return findings;
  }

  /**
   * 2. Detect unauthorized price escalation
   */
  async detectUnauthorizedEscalation(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    const contracts = await prisma.contract.findMany({
      where: {
        organizationId: context.organizationId,
        status: 'Active',
        escalationType: { not: null },
      },
      include: {
        rateTables: {
          orderBy: { effectiveDate: 'asc' },
        },
        amendments: {
          orderBy: { effectiveDate: 'desc' },
        },
        clauses: {
          where: { clauseType: 'Escalation' },
        },
        vendor: {
          include: {
            invoices: {
              where: {
                status: { in: ['Pending', 'Approved'] },
              },
              include: {
                lineItems: true,
              },
              orderBy: { invoiceDate: 'desc' },
              take: 24, // Last 2 years of monthly invoices
            },
          },
        },
      },
    });

    for (const contract of contracts) {
      if (!contract.escalationPercent) continue;

      const allowedAnnualIncrease = contract.escalationPercent / 100;
      const invoices = contract.vendor.invoices;

      // Group invoices by year
      const invoicesByYear = new Map<number, typeof invoices>();
      invoices.forEach((invoice) => {
        const year = invoice.invoiceDate.getFullYear();
        if (!invoicesByYear.has(year)) {
          invoicesByYear.set(year, []);
        }
        invoicesByYear.get(year)!.push(invoice);
      });

      const years = Array.from(invoicesByYear.keys()).sort();
      
      for (let i = 1; i < years.length; i++) {
        const previousYear = years[i - 1];
        const currentYear = years[i];

        const previousInvoices = invoicesByYear.get(previousYear)!;
        const currentInvoices = invoicesByYear.get(currentYear)!;

        // Calculate average monthly charge
        const previousAvg = this.calculateAverageTotal(previousInvoices);
        const currentAvg = this.calculateAverageTotal(currentInvoices);

        const actualIncrease = (currentAvg - previousAvg) / previousAvg;

        if (actualIncrease > allowedAnnualIncrease + 0.005) {
          // 0.5% tolerance
          const excessIncrease = actualIncrease - allowedAnnualIncrease;
          const excessAmount = previousAvg * excessIncrease;
          const annualExcess = excessAmount * 12;

          // Check if there's a recent amendment
          const hasAmendment = contract.amendments.some((amendment) => {
            const amendmentYear = amendment.effectiveDate.getFullYear();
            return amendmentYear === currentYear || amendmentYear === previousYear;
          });

          if (!hasAmendment) {
            findings.push({
              type: 'UnauthorizedEscalation',
              severity: 'High',
              title: `Unauthorized ${(excessIncrease * 100).toFixed(1)}% price increase`,
              description: `Contract allows ${(allowedAnnualIncrease * 100).toFixed(1)}% annual escalation, but rates increased by ${(actualIncrease * 100).toFixed(1)}% from ${previousYear} to ${currentYear}. No amendment on file.`,
              dollarAmount: excessAmount,
              isRecurring: true,
              annualizedAmount: annualExcess,
              confidenceScore: 85,
              recommendedAction: 'Request rate correction or amendment documentation',
              calculationDetails: {
                contractEscalation: contract.escalationPercent,
                allowedIncrease: allowedAnnualIncrease,
                actualIncrease: actualIncrease,
                previousYearAverage: previousAvg,
                currentYearAverage: currentAvg,
                excessAmount: excessAmount,
                hasAmendment: hasAmendment,
              },
              invoiceIds: currentInvoices.map((inv) => inv.id),
              contractIds: [contract.id],
              clauseIds: contract.clauses.map((c) => c.id),
              lineItemIds: currentInvoices.flatMap((inv) =>
                inv.lineItems.map((li) => li.id)
              ),
            });
          }
        }
      }
    }

    return findings;
  }

  /**
   * 3. Detect duplicate invoices
   */
  async detectDuplicateInvoices(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    const invoices = await prisma.invoice.findMany({
      where: {
        organizationId: context.organizationId,
        status: { in: ['Pending', 'Approved'] },
      },
      include: {
        lineItems: true,
        vendor: true,
      },
      orderBy: { invoiceDate: 'desc' },
    });

    // Check for exact duplicates
    const invoiceMap = new Map<string, typeof invoices[0]>();
    const duplicates = new Map<string, typeof invoices[0][]>();

    for (const invoice of invoices) {
      const key = `${invoice.vendorId}-${invoice.invoiceNumber}-${invoice.totalAmount}`;
      
      if (invoiceMap.has(key)) {
        const original = invoiceMap.get(key)!;
        if (!duplicates.has(key)) {
          duplicates.set(key, [original]);
        }
        duplicates.get(key)!.push(invoice);
      } else {
        invoiceMap.set(key, invoice);
      }
    }

    // Create findings for exact duplicates
    for (const [key, dupeGroup] of duplicates) {
      const [original, ...dups] = dupeGroup;
      
      for (const dup of dups) {
        findings.push({
          type: 'Duplicate',
          severity: 'Critical',
          title: `Exact duplicate invoice: ${dup.invoiceNumber}`,
          description: `Invoice ${dup.invoiceNumber} from ${original.vendor.name} is an exact duplicate of invoice dated ${original.invoiceDate.toLocaleDateString()}. Same invoice number, amount ($${dup.totalAmount}), and vendor.`,
          dollarAmount: dup.totalAmount,
          isRecurring: false,
          confidenceScore: 99,
          recommendedAction: 'Reject duplicate invoice immediately',
          calculationDetails: {
            originalInvoiceDate: original.invoiceDate,
            duplicateInvoiceDate: dup.invoiceDate,
            invoiceNumber: dup.invoiceNumber,
            amount: dup.totalAmount,
            matchType: 'exact',
          },
          invoiceIds: [original.id, dup.id],
          contractIds: [],
          clauseIds: [],
          lineItemIds: [...original.lineItems, ...dup.lineItems].map((li) => li.id),
        });
      }
    }

    // Check for fuzzy duplicates (same vendor, similar amount, overlapping period)
    for (let i = 0; i < invoices.length; i++) {
      for (let j = i + 1; j < invoices.length; j++) {
        const inv1 = invoices[i];
        const inv2 = invoices[j];

        if (inv1.vendorId !== inv2.vendorId) continue;

        // Check amount similarity (within 5%)
        const amountDiff = Math.abs(inv1.totalAmount - inv2.totalAmount);
        const amountPct = amountDiff / Math.max(inv1.totalAmount, inv2.totalAmount);
        
        if (amountPct > 0.05) continue;

        // Check period overlap
        const hasOverlap = this.periodsOverlap(
          inv1.servicePeriodStart,
          inv1.servicePeriodEnd,
          inv2.servicePeriodStart,
          inv2.servicePeriodEnd
        );

        if (!hasOverlap) continue;

        // Check line item similarity
        const similarity = this.compareInvoiceLineItems(
          inv1.lineItems,
          inv2.lineItems
        );

        if (similarity > this.DUPLICATE_THRESHOLD) {
          findings.push({
            type: 'Duplicate',
            severity: 'High',
            title: `Potential duplicate: ${inv2.invoiceNumber}`,
            description: `Invoice ${inv2.invoiceNumber} is ${(similarity * 100).toFixed(0)}% similar to invoice ${inv1.invoiceNumber} from ${inv1.vendor.name}. Amounts within ${(amountPct * 100).toFixed(1)}%, overlapping service periods.`,
            dollarAmount: inv2.totalAmount,
            isRecurring: false,
            confidenceScore: Math.round(similarity * 100),
            recommendedAction: 'Review for potential duplicate billing',
            calculationDetails: {
              invoice1: inv1.invoiceNumber,
              invoice2: inv2.invoiceNumber,
              similarity: similarity,
              amountDifference: amountDiff,
              amountDifferencePercent: amountPct,
            },
            invoiceIds: [inv1.id, inv2.id],
            contractIds: [],
            clauseIds: [],
            lineItemIds: [...inv1.lineItems, ...inv2.lineItems].map((li) => li.id),
          });
        }
      }
    }

    return findings;
  }

  /**
   * 4. Detect frequency non-compliance
   */
  async detectFrequencyNonCompliance(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    const contracts = await prisma.contract.findMany({
      where: {
        organizationId: context.organizationId,
        status: 'Active',
      },
      include: {
        clauses: {
          where: { clauseType: 'Frequency' },
        },
        vendor: {
          include: {
            invoices: {
              where: {
                status: { in: ['Pending', 'Approved'] },
              },
              include: {
                lineItems: true,
              },
            },
          },
        },
      },
    });

    for (const contract of contracts) {
      if (contract.clauses.length === 0) continue;

      // Parse frequency from clause (simplified)
      const frequencyClause = contract.clauses[0];
      const frequencyMatch = frequencyClause.content.match(
        /(\d+)\s*(?:times?\s*per|visits?\s*per|\/)?\s*(week|month|year)/i
      );

      if (!frequencyMatch) continue;

      const requiredVisits = parseInt(frequencyMatch[1]);
      const period = frequencyMatch[2].toLowerCase();

      // Analyze invoices for compliance
      const recentInvoices = contract.vendor.invoices
        .filter((inv) => inv.invoiceDate >= new Date(Date.now() - 90 * 24 * 60 * 60 * 1000))
        .sort((a, b) => b.invoiceDate.getTime() - a.invoiceDate.getTime());

      if (recentInvoices.length === 0) continue;

      // Count visits from invoice line items (simplified pattern matching)
      for (const invoice of recentInvoices) {
        for (const lineItem of invoice.lineItems) {
          const description = lineItem.description.toLowerCase();
          const visitMatch = description.match(/(\d+)\s*visit/i);

          if (visitMatch) {
            const claimedVisits = parseInt(visitMatch[1]);
            let expectedVisits = requiredVisits;

            // Adjust expected visits based on service period
            if (invoice.servicePeriodStart && invoice.servicePeriodEnd) {
              const daysInPeriod = Math.ceil(
                (invoice.servicePeriodEnd.getTime() - invoice.servicePeriodStart.getTime()) /
                  (24 * 60 * 60 * 1000)
              );

              if (period === 'week') {
                expectedVisits = Math.ceil((daysInPeriod / 7) * requiredVisits);
              } else if (period === 'month') {
                expectedVisits = Math.ceil((daysInPeriod / 30) * requiredVisits);
              }
            }

            if (claimedVisits < expectedVisits) {
              const missedVisits = expectedVisits - claimedVisits;
              const estimatedValue = (lineItem.lineAmount / claimedVisits) * missedVisits;

              findings.push({
                type: 'FrequencyNonCompliance',
                severity: 'Medium',
                title: `Under-service detected: ${missedVisits} visits short`,
                description: `Contract requires ${requiredVisits} visits per ${period}, but invoice claims only ${claimedVisits} visits for the service period.`,
                dollarAmount: estimatedValue,
                isRecurring: true,
                annualizedAmount: estimatedValue * 12,
                confidenceScore: 75,
                recommendedAction: 'Verify service logs and request credit for missed visits',
                calculationDetails: {
                  requiredVisits: expectedVisits,
                  claimedVisits: claimedVisits,
                  missedVisits: missedVisits,
                  estimatedValuePerVisit: lineItem.lineAmount / claimedVisits,
                  estimatedCreditDue: estimatedValue,
                },
                invoiceIds: [invoice.id],
                contractIds: [contract.id],
                clauseIds: [frequencyClause.id],
                lineItemIds: [lineItem.id],
              });
            }
          }
        }
      }
    }

    return findings;
  }

  /**
   * 5. Detect emergency misclassification
   */
  async detectEmergencyMisclassification(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    const contracts = await prisma.contract.findMany({
      where: {
        organizationId: context.organizationId,
        status: 'Active',
      },
      include: {
        clauses: {
          where: { clauseType: 'Emergency' },
        },
        rateTables: {
          where: { timeOfDay: { in: ['emergency', 'after-hours'] } },
        },
        vendor: {
          include: {
            invoices: {
              where: {
                status: { in: ['Pending'] },
              },
              include: {
                lineItems: true,
              },
            },
          },
        },
      },
    });

    for (const contract of contracts) {
      const emergencyRate = contract.rateTables.find(
        (rt) => rt.timeOfDay === 'emergency'
      );
      const regularRate = contract.rateTables.find((rt) => rt.timeOfDay === 'regular');

      if (!emergencyRate || !regularRate) continue;

      for (const invoice of contract.vendor.invoices) {
        for (const lineItem of invoice.lineItems) {
          const description = lineItem.description.toLowerCase();
          const isEmergencyKeyword =
            description.includes('emergency') ||
            description.includes('after hours') ||
            description.includes('after-hours') ||
            description.includes('callout');

          if (isEmergencyKeyword && lineItem.unitRate >= emergencyRate.rateAmount * 0.95) {
            // Check if it's really an emergency
            // In a real system, this would check timestamps, work orders, etc.
            // For MVP, we flag for manual review

            const overcharge =
              (lineItem.unitRate - regularRate.rateAmount) * lineItem.quantity;

            findings.push({
              type: 'EmergencyMisclassification',
              severity: 'Medium',
              title: 'Possible emergency rate misclassification',
              description: `Line item billed at emergency rate ($${lineItem.unitRate}/${lineItem.unit}) but requires verification. If not a true emergency per contract terms, regular rate should be $${regularRate.rateAmount}/${regularRate.unit}.`,
              dollarAmount: overcharge,
              isRecurring: false,
              confidenceScore: 60,
              recommendedAction:
                'Review work order and timestamps to verify emergency classification',
              calculationDetails: {
                emergencyRate: emergencyRate.rateAmount,
                regularRate: regularRate.rateAmount,
                billedRate: lineItem.unitRate,
                quantity: lineItem.quantity,
                potentialOvercharge: overcharge,
                needsEvidence: 'Work order or timestamp verification required',
              },
              invoiceIds: [invoice.id],
              contractIds: [contract.id],
              clauseIds: contract.clauses.map((c) => c.id),
              lineItemIds: [lineItem.id],
            });
          }
        }
      }
    }

    return findings;
  }

  /**
   * 6. Detect renewal risks
   */
  async detectRenewalRisks(context: AuditContext): Promise<Finding[]> {
    const findings: Finding[] = [];

    const now = new Date();
    const ninetyDaysFromNow = new Date(now.getTime() + 90 * 24 * 60 * 60 * 1000);

    const contracts = await prisma.contract.findMany({
      where: {
        organizationId: context.organizationId,
        status: 'Active',
        renewalDate: {
          lte: ninetyDaysFromNow,
          gte: now,
        },
      },
      include: {
        vendor: true,
        rateTables: true,
      },
    });

    for (const contract of contracts) {
      if (!contract.renewalDate) continue;

      const daysUntilRenewal = Math.ceil(
        (contract.renewalDate.getTime() - now.getTime()) / (24 * 60 * 60 * 1000)
      );

      let severity = 'Low';
      if (daysUntilRenewal <= 30) severity = 'High';
      else if (daysUntilRenewal <= 60) severity = 'Medium';

      // Calculate current annual spend
      const avgRate = contract.rateTables.length > 0
        ? contract.rateTables.reduce((sum, rt) => sum + rt.rateAmount, 0) / contract.rateTables.length
        : 0;

      findings.push({
        type: 'RenewalRisk',
        severity,
        title: `Contract renewal in ${daysUntilRenewal} days`,
        description: `Contract ${contract.contractNumber} with ${contract.vendor.name} is up for renewal on ${contract.renewalDate.toLocaleDateString()}. ${contract.autoRenew ? 'Auto-renewal enabled.' : 'Manual renewal required.'} Review rates and terms before renewal.`,
        dollarAmount: 0,
        isRecurring: false,
        confidenceScore: 100,
        recommendedAction: contract.autoRenew
          ? 'Review contract and disable auto-renewal if renegotiation desired'
          : 'Initiate renewal negotiations or find alternative vendor',
        calculationDetails: {
          daysUntilRenewal,
          autoRenew: contract.autoRenew,
          currentAverageRate: avgRate,
        },
        invoiceIds: [],
        contractIds: [contract.id],
        clauseIds: [],
        lineItemIds: [],
      });
    }

    return findings;
  }

  /**
   * Helper: Calculate string similarity
   */
  private calculateStringSimilarity(str1: string, str2: string): number {
    const tokens1 = tokenizer.tokenize(str1.toLowerCase()) || [];
    const tokens2 = tokenizer.tokenize(str2.toLowerCase()) || [];

    const set1 = new Set(tokens1);
    const set2 = new Set(tokens2);

    const intersection = new Set([...set1].filter((x) => set2.has(x)));
    const union = new Set([...set1, ...set2]);

    return intersection.size / union.size;
  }

  /**
   * Helper: Calculate average invoice total
   */
  private calculateAverageTotal(invoices: any[]): number {
    if (invoices.length === 0) return 0;
    const sum = invoices.reduce((acc, inv) => acc + inv.totalAmount, 0);
    return sum / invoices.length;
  }

  /**
   * Helper: Check if date periods overlap
   */
  private periodsOverlap(
    start1: Date | null,
    end1: Date | null,
    start2: Date | null,
    end2: Date | null
  ): boolean {
    if (!start1 || !end1 || !start2 || !end2) return false;
    return start1 <= end2 && start2 <= end1;
  }

  /**
   * Helper: Compare invoice line items for similarity
   */
  private compareInvoiceLineItems(items1: any[], items2: any[]): number {
    if (items1.length === 0 || items2.length === 0) return 0;

    let totalSimilarity = 0;
    let comparisons = 0;

    for (const item1 of items1) {
      for (const item2 of items2) {
        const descSimilarity = this.calculateStringSimilarity(
          item1.description,
          item2.description
        );
        const amountDiff = Math.abs(item1.lineAmount - item2.lineAmount);
        const amountSimilarity = 1 - amountDiff / Math.max(item1.lineAmount, item2.lineAmount);

        totalSimilarity += (descSimilarity + amountSimilarity) / 2;
        comparisons++;
      }
    }

    return comparisons > 0 ? totalSimilarity / comparisons : 0;
  }
}
