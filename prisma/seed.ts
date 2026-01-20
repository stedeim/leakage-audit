import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcryptjs';

const prisma = new PrismaClient();

async function main() {
  console.log('🌱 Seeding database...');

  // Create roles and permissions
  const permissions = [
    { name: 'contracts.view', description: 'View contracts', category: 'contracts' },
    { name: 'contracts.create', description: 'Create contracts', category: 'contracts' },
    { name: 'contracts.edit', description: 'Edit contracts', category: 'contracts' },
    { name: 'invoices.view', description: 'View invoices', category: 'invoices' },
    { name: 'invoices.upload', description: 'Upload invoices', category: 'invoices' },
    { name: 'findings.view', description: 'View findings', category: 'findings' },
    { name: 'findings.approve', description: 'Approve findings', category: 'findings' },
    { name: 'findings.reject', description: 'Reject findings', category: 'findings' },
    { name: 'reports.view', description: 'View reports', category: 'reports' },
    { name: 'reports.export', description: 'Export reports', category: 'reports' },
    { name: 'admin.users', description: 'Manage users', category: 'admin' },
    { name: 'admin.billing', description: 'Manage billing', category: 'admin' },
  ];

  for (const perm of permissions) {
    await prisma.permission.upsert({
      where: { name: perm.name },
      update: {},
      create: perm,
    });
  }

  const roles = [
    { name: 'Owner', description: 'Organization owner with full access' },
    { name: 'CFO', description: 'Chief Financial Officer' },
    { name: 'AssetManager', description: 'Asset Manager' },
    { name: 'PropertyManager', description: 'Property Manager' },
    { name: 'APClerk', description: 'Accounts Payable Clerk' },
    { name: 'Admin', description: 'System Administrator' },
  ];

  for (const role of roles) {
    await prisma.role.upsert({
      where: { name: role.name },
      update: {},
      create: role,
    });
  }

  // Assign permissions to roles
  const ownerRole = await prisma.role.findUnique({ where: { name: 'Owner' } });
  const allPermissions = await prisma.permission.findMany();
  
  if (ownerRole) {
    for (const permission of allPermissions) {
      await prisma.rolePermission.upsert({
        where: {
          roleId_permissionId: {
            roleId: ownerRole.id,
            permissionId: permission.id,
          },
        },
        update: {},
        create: {
          roleId: ownerRole.id,
          permissionId: permission.id,
        },
      });
    }
  }

  // Create demo organization
  const demoOrg = await prisma.organization.upsert({
    where: { slug: 'demo-properties' },
    update: {},
    create: {
      name: 'Demo Properties LLC',
      slug: 'demo-properties',
    },
  });

  console.log('✅ Created demo organization:', demoOrg.name);

  // Create demo user
  const passwordHash = await bcrypt.hash('demo123', 10);
  const demoUser = await prisma.user.upsert({
    where: { email: 'demo@example.com' },
    update: {},
    create: {
      email: 'demo@example.com',
      name: 'Demo User',
      passwordHash,
      organizationId: demoOrg.id,
    },
  });

  // Assign Owner role to demo user
  if (ownerRole) {
    await prisma.userRole.upsert({
      where: {
        userId_roleId: {
          userId: demoUser.id,
          roleId: ownerRole.id,
        },
      },
      update: {},
      create: {
        userId: demoUser.id,
        roleId: ownerRole.id,
      },
    });
  }

  console.log('✅ Created demo user: demo@example.com / demo123');

  // Create portfolio
  const demoPortfolio = await prisma.portfolio.create({
    data: {
      organizationId: demoOrg.id,
      name: 'Downtown Portfolio',
      description: 'Office and retail properties in downtown district',
    },
  });

  console.log('✅ Created portfolio:', demoPortfolio.name);

  // Create properties
  const properties = [
    {
      name: 'Main Street Office',
      address: '123 Main Street',
      city: 'New York',
      state: 'NY',
      zipCode: '10001',
      internalCode: 'PROP-001',
    },
    {
      name: 'Broadway Retail Center',
      address: '456 Broadway',
      city: 'New York',
      state: 'NY',
      zipCode: '10013',
      internalCode: 'PROP-002',
    },
    {
      name: 'Park Avenue Tower',
      address: '789 Park Avenue',
      city: 'New York',
      state: 'NY',
      zipCode: '10022',
      internalCode: 'PROP-003',
    },
  ];

  const createdProperties = [];
  for (const prop of properties) {
    const property = await prisma.property.create({
      data: {
        ...prop,
        portfolioId: demoPortfolio.id,
      },
    });
    createdProperties.push(property);
    console.log('✅ Created property:', property.name);
  }

  // Create vendors
  const vendors = [
    {
      name: 'GreenScape Landscaping Inc.',
      normalizedName: 'greenscape landscaping',
      email: 'billing@greenscape.com',
      phone: '555-0100',
    },
    {
      name: 'CoolAir HVAC Services',
      normalizedName: 'coolair hvac services',
      email: 'invoices@coolair.com',
      phone: '555-0200',
    },
    {
      name: 'QuickFix Plumbing',
      normalizedName: 'quickfix plumbing',
      email: 'accounts@quickfix.com',
      phone: '555-0300',
    },
    {
      name: 'SecureGuard Security',
      normalizedName: 'secureguard security',
      email: 'billing@secureguard.com',
      phone: '555-0400',
    },
    {
      name: 'CleanPro Janitorial',
      normalizedName: 'cleanpro janitorial',
      email: 'ar@cleanpro.com',
      phone: '555-0500',
    },
  ];

  const createdVendors = [];
  for (const vendor of vendors) {
    const v = await prisma.vendor.create({
      data: {
        ...vendor,
        organizationId: demoOrg.id,
      },
    });
    createdVendors.push(v);
    console.log('✅ Created vendor:', v.name);
  }

  // Create contracts
  const now = new Date();
  const oneYearAgo = new Date(now.getFullYear() - 1, now.getMonth(), now.getDate());
  const oneYearFromNow = new Date(now.getFullYear() + 1, now.getMonth(), now.getDate());
  const sixMonthsFromNow = new Date(now.getFullYear(), now.getMonth() + 6, now.getDate());

  const contracts = [
    {
      vendorId: createdVendors[0].id, // GreenScape
      contractNumber: 'LSC-2024-001',
      serviceCategory: 'Landscaping',
      status: 'Active',
      effectiveDate: oneYearAgo,
      expirationDate: oneYearFromNow,
      renewalDate: sixMonthsFromNow,
      termMonths: 24,
      autoRenew: true,
      escalationType: 'Fixed',
      escalationPercent: 3.0,
      escalationFrequency: 'Annual',
      properties: [createdProperties[0].id, createdProperties[1].id],
    },
    {
      vendorId: createdVendors[1].id, // CoolAir
      contractNumber: 'HVAC-2024-002',
      serviceCategory: 'HVAC Maintenance',
      status: 'Active',
      effectiveDate: oneYearAgo,
      expirationDate: oneYearFromNow,
      renewalDate: sixMonthsFromNow,
      termMonths: 24,
      autoRenew: false,
      escalationType: 'CPI',
      cpiCapPercent: 4.0,
      escalationFrequency: 'Annual',
      properties: [createdProperties[0].id, createdProperties[2].id],
    },
    {
      vendorId: createdVendors[2].id, // QuickFix
      contractNumber: 'PLM-2024-003',
      serviceCategory: 'Plumbing',
      status: 'Active',
      effectiveDate: oneYearAgo,
      expirationDate: oneYearFromNow,
      renewalDate: sixMonthsFromNow,
      termMonths: 12,
      autoRenew: true,
      escalationType: 'RequiresAmendment',
      properties: [createdProperties[0].id, createdProperties[1].id, createdProperties[2].id],
    },
  ];

  const createdContracts = [];
  for (const contract of contracts) {
    const propertyIds = contract.properties;
    const { properties, ...contractData } = contract;

    const c = await prisma.contract.create({
      data: contractData,
    });

    // Link properties
    for (const propId of propertyIds) {
      await prisma.contractProperty.create({
        data: {
          contractId: c.id,
          propertyId: propId,
        },
      });
    }

    createdContracts.push(c);
    console.log('✅ Created contract:', c.contractNumber);
  }

  // Create contract clauses for first contract (GreenScape)
  const clauses = [
    {
      contractId: createdContracts[0].id,
      clauseType: 'Rate',
      clauseNumber: '3.1',
      title: 'Service Rates',
      content: 'Weekly lawn maintenance shall be provided at a rate of $250 per visit for properties under 10,000 square feet.',
      pageNumber: 3,
    },
    {
      contractId: createdContracts[0].id,
      clauseType: 'Frequency',
      clauseNumber: '2.2',
      title: 'Service Frequency',
      content: 'Contractor shall provide lawn maintenance services twice per week during growing season (April-October) and once per week during dormant season (November-March).',
      pageNumber: 2,
    },
    {
      contractId: createdContracts[0].id,
      clauseType: 'Escalation',
      clauseNumber: '4.1',
      title: 'Price Escalation',
      content: 'Service rates may be increased by up to 3% annually on the anniversary date, with 60 days written notice.',
      pageNumber: 4,
    },
    {
      contractId: createdContracts[0].id,
      clauseType: 'Emergency',
      clauseNumber: '5.3',
      title: 'Emergency Services',
      content: 'Emergency storm cleanup services shall be billed at 1.5x the standard hourly rate of $85/hour. Emergency services are defined as response within 4 hours to storm damage, fallen trees, or safety hazards.',
      pageNumber: 5,
    },
  ];

  for (const clause of clauses) {
    await prisma.contractClause.create({ data: clause });
  }
  console.log('✅ Created contract clauses');

  // Create rate tables
  const rateTables = [
    {
      contractId: createdContracts[0].id,
      serviceDescription: 'Weekly Lawn Maintenance',
      unit: 'visit',
      rateAmount: 250.0,
      timeOfDay: 'regular',
    },
    {
      contractId: createdContracts[0].id,
      serviceDescription: 'Hourly Labor',
      unit: 'hour',
      rateAmount: 85.0,
      timeOfDay: 'regular',
    },
    {
      contractId: createdContracts[0].id,
      serviceDescription: 'Emergency Hourly Labor',
      unit: 'hour',
      rateAmount: 127.5,
      timeOfDay: 'emergency',
    },
    {
      contractId: createdContracts[1].id,
      serviceDescription: 'Monthly HVAC Maintenance',
      unit: 'month',
      rateAmount: 450.0,
      timeOfDay: 'regular',
    },
    {
      contractId: createdContracts[1].id,
      serviceDescription: 'After-Hours Service Call',
      unit: 'visit',
      rateAmount: 350.0,
      timeOfDay: 'after-hours',
    },
  ];

  for (const rate of rateTables) {
    await prisma.contractRateTable.create({ data: rate });
  }
  console.log('✅ Created rate tables');

  // Create invoices with intentional issues
  const invoiceDate1 = new Date(now.getFullYear(), now.getMonth() - 1, 15);
  const invoiceDate2 = new Date(now.getFullYear(), now.getMonth() - 1, 20);
  const invoiceDate3 = new Date(now.getFullYear(), now.getMonth(), 5);

  const invoice1 = await prisma.invoice.create({
    data: {
      organizationId: demoOrg.id,
      vendorId: createdVendors[0].id,
      invoiceNumber: 'INV-2024-1001',
      invoiceDate: invoiceDate1,
      servicePeriodStart: new Date(invoiceDate1.getFullYear(), invoiceDate1.getMonth() - 1, 1),
      servicePeriodEnd: new Date(invoiceDate1.getFullYear(), invoiceDate1.getMonth(), 0),
      subtotal: 2150.0,
      taxAmount: 172.0,
      totalAmount: 2322.0,
      status: 'Pending',
      processingStatus: 'Completed',
      processedAt: now,
    },
  });

  // Invoice 1 line items - includes rate mismatch
  await prisma.invoiceLineItem.create({
    data: {
      invoiceId: invoice1.id,
      lineNumber: 1,
      description: 'Weekly lawn maintenance - Main Street Office',
      propertyId: createdProperties[0].id,
      quantity: 4,
      unit: 'visit',
      unitRate: 275.0, // Overcharged! Contract rate is $250
      lineAmount: 1100.0,
    },
  });

  await prisma.invoiceLineItem.create({
    data: {
      invoiceId: invoice1.id,
      lineNumber: 2,
      description: 'Weekly lawn maintenance - Broadway Retail',
      propertyId: createdProperties[1].id,
      quantity: 4,
      unit: 'visit',
      unitRate: 250.0, // Correct
      lineAmount: 1000.0,
    },
  });

  await prisma.invoiceLineItem.create({
    data: {
      invoiceId: invoice1.id,
      lineNumber: 3,
      description: 'Mulch installation',
      propertyId: createdProperties[0].id,
      quantity: 1,
      unit: 'service',
      unitRate: 50.0,
      lineAmount: 50.0,
    },
  });

  console.log('✅ Created invoice 1 with rate mismatch');

  // Invoice 2 - duplicate of invoice 1
  const invoice2 = await prisma.invoice.create({
    data: {
      organizationId: demoOrg.id,
      vendorId: createdVendors[0].id,
      invoiceNumber: 'INV-2024-1001-DUPLICATE',
      invoiceDate: invoiceDate2,
      servicePeriodStart: new Date(invoiceDate1.getFullYear(), invoiceDate1.getMonth() - 1, 1),
      servicePeriodEnd: new Date(invoiceDate1.getFullYear(), invoiceDate1.getMonth(), 0),
      subtotal: 2150.0,
      taxAmount: 172.0,
      totalAmount: 2322.0,
      status: 'Pending',
      processingStatus: 'Completed',
      processedAt: now,
    },
  });

  await prisma.invoiceLineItem.create({
    data: {
      invoiceId: invoice2.id,
      lineNumber: 1,
      description: 'Weekly lawn maintenance - Main Street Office',
      propertyId: createdProperties[0].id,
      quantity: 4,
      unit: 'visit',
      unitRate: 275.0,
      lineAmount: 1100.0,
    },
  });

  console.log('✅ Created invoice 2 (duplicate)');

  // Invoice 3 - emergency misclassification
  const invoice3 = await prisma.invoice.create({
    data: {
      organizationId: demoOrg.id,
      vendorId: createdVendors[0].id,
      invoiceNumber: 'INV-2024-1003',
      invoiceDate: invoiceDate3,
      servicePeriodStart: invoiceDate3,
      servicePeriodEnd: invoiceDate3,
      subtotal: 637.5,
      taxAmount: 51.0,
      totalAmount: 688.5,
      status: 'Pending',
      processingStatus: 'Completed',
      processedAt: now,
    },
  });

  await prisma.invoiceLineItem.create({
    data: {
      invoiceId: invoice3.id,
      lineNumber: 1,
      description: 'Emergency storm cleanup - fallen branch removal',
      propertyId: createdProperties[0].id,
      quantity: 5,
      unit: 'hour',
      unitRate: 127.5, // Emergency rate, but was this actually an emergency?
      lineAmount: 637.5,
    },
  });

  console.log('✅ Created invoice 3 (emergency misclassification)');

  // Create billing plan
  await prisma.billingPlan.create({
    data: {
      organizationId: demoOrg.id,
      planName: 'Standard',
      baseFee: 500.0,
      savingsSharePercent: 25.0,
      billingCycle: 'monthly',
    },
  });

  console.log('✅ Created billing plan');

  console.log('🎉 Seeding completed!');
  console.log('\nDemo credentials:');
  console.log('Email: demo@example.com');
  console.log('Password: demo123');
}

main()
  .catch((e) => {
    console.error('Error seeding database:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
