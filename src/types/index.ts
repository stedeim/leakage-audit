import 'next-auth';

declare module 'next-auth' {
  interface User {
    id: string;
    email: string;
    name?: string | null;
    organizationId: string;
    organizationSlug: string;
    roles: string[];
    permissions: string[];
  }

  interface Session {
    user: User;
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    id: string;
    organizationId: string;
    organizationSlug: string;
    roles: string[];
    permissions: string[];
  }
}

export interface Finding {
  id: string;
  findingNumber: string;
  type: string;
  severity: string;
  status: string;
  title: string;
  description: string;
  dollarAmount: number;
  isRecurring: boolean;
  annualizedAmount: number | null;
  confidenceScore: number;
  recommendedAction: string;
  calculationDetails: any;
  createdAt: Date;
  updatedAt: Date;
}

export interface Invoice {
  id: string;
  invoiceNumber: string;
  invoiceDate: Date;
  totalAmount: number;
  status: string;
  vendor: {
    id: string;
    name: string;
  };
  lineItems: InvoiceLineItem[];
}

export interface InvoiceLineItem {
  id: string;
  lineNumber: number;
  description: string;
  quantity: number;
  unit: string | null;
  unitRate: number;
  lineAmount: number;
}

export interface Contract {
  id: string;
  contractNumber: string | null;
  serviceCategory: string;
  status: string;
  effectiveDate: Date;
  expirationDate: Date | null;
  renewalDate: Date | null;
  vendor: {
    id: string;
    name: string;
  };
}

export interface DashboardStats {
  verifiedAnnualSavings: number;
  verifiedMonthlySavings: number;
  findingsAwaitingApproval: number;
  vendorsOutOfCompliance: number;
  totalFindings: number;
  renewalsDueSoon: number;
}
