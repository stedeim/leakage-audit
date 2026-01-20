import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth';
import prisma from '@/lib/prisma';
import { DollarSign, AlertTriangle, Building2, TrendingUp, Calendar } from 'lucide-react';
import Link from 'next/link';

export default async function DashboardPage() {
  const session = await getServerSession(authOptions);
  if (!session) return null;

  const organizationId = session.user.organizationId;

  // Get dashboard statistics
  const [
    approvedFindings,
    pendingFindings,
    vendors,
    upcomingRenewals,
    recentFindings
  ] = await Promise.all([
    prisma.finding.findMany({
      where: {
        organizationId,
        status: 'ClientApproved',
      },
    }),
    prisma.finding.count({
      where: {
        organizationId,
        status: { in: ['New', 'UnderReview'] },
      },
    }),
    prisma.vendor.findMany({
      where: { organizationId },
      include: {
        _count: {
          select: {
            invoices: {
              where: {
                status: 'Pending',
              },
            },
          },
        },
      },
    }),
    prisma.contract.count({
      where: {
        organizationId,
        status: 'Active',
        renewalDate: {
          lte: new Date(Date.now() + 90 * 24 * 60 * 60 * 1000),
          gte: new Date(),
        },
      },
    }),
    prisma.finding.findMany({
      where: {
        organizationId,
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
      orderBy: {
        createdAt: 'desc',
      },
      take: 10,
    }),
  ]);

  const verifiedAnnualSavings = approvedFindings.reduce(
    (sum, f) => sum + (f.annualizedAmount || 0),
    0
  );
  const verifiedMonthlySavings = verifiedAnnualSavings / 12;

  const vendorsWithIssues = vendors.filter(v => {
    // Count findings for this vendor
    const vendorFindings = recentFindings.filter(f => 
      f.invoices.some(fi => fi.invoice.vendorId === v.id)
    );
    return vendorFindings.length > 0;
  }).length;

  const stats = [
    {
      name: 'Verified Annual Savings',
      value: `$${verifiedAnnualSavings.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
      icon: DollarSign,
      color: 'text-green-600',
      bgColor: 'bg-green-50',
    },
    {
      name: 'Monthly Savings Protected',
      value: `$${verifiedMonthlySavings.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
      icon: TrendingUp,
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
    },
    {
      name: 'Findings Awaiting Approval',
      value: pendingFindings.toString(),
      icon: AlertTriangle,
      color: 'text-yellow-600',
      bgColor: 'bg-yellow-50',
    },
    {
      name: 'Vendors Out of Compliance',
      value: vendorsWithIssues.toString(),
      icon: Building2,
      color: 'text-red-600',
      bgColor: 'bg-red-50',
    },
    {
      name: 'Renewals Due (90 days)',
      value: upcomingRenewals.toString(),
      icon: Calendar,
      color: 'text-purple-600',
      bgColor: 'bg-purple-50',
    },
  ];

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'Critical':
        return 'bg-red-100 text-red-800';
      case 'High':
        return 'bg-orange-100 text-orange-800';
      case 'Medium':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-blue-100 text-blue-800';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'New':
        return 'bg-blue-100 text-blue-800';
      case 'UnderReview':
        return 'bg-yellow-100 text-yellow-800';
      case 'ClientApproved':
        return 'bg-green-100 text-green-800';
      case 'ClientRejected':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-slate-100 text-slate-800';
    }
  };

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div>
        <h1 className="text-3xl font-bold text-slate-900">Dashboard</h1>
        <p className="mt-2 text-sm text-slate-600">
          Monitor your vendor audit performance and savings
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.name}
              className="bg-white overflow-hidden shadow-sm rounded-lg border border-slate-200"
            >
              <div className="p-6">
                <div className="flex items-center">
                  <div className={`flex-shrink-0 p-3 rounded-lg ${stat.bgColor}`}>
                    <Icon className={`h-6 w-6 ${stat.color}`} />
                  </div>
                  <div className="ml-5 w-0 flex-1">
                    <dl>
                      <dt className="text-sm font-medium text-slate-600 truncate">
                        {stat.name}
                      </dt>
                      <dd className="text-2xl font-bold text-slate-900">
                        {stat.value}
                      </dd>
                    </dl>
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Recent Findings */}
      <div className="bg-white shadow-sm rounded-lg border border-slate-200">
        <div className="px-6 py-4 border-b border-slate-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-slate-900">Recent Findings</h2>
            <Link
              href="/dashboard/findings"
              className="text-sm font-medium text-blue-600 hover:text-blue-700"
            >
              View all →
            </Link>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Finding
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Vendor
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Type
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Severity
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Amount
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-700 uppercase tracking-wider">
                  Date
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-200">
              {recentFindings.map((finding) => (
                <tr key={finding.id} className="hover:bg-slate-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <Link
                      href={`/dashboard/findings/${finding.id}`}
                      className="text-sm font-medium text-blue-600 hover:text-blue-700"
                    >
                      {finding.findingNumber}
                    </Link>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-900">
                    {finding.invoices[0]?.invoice.vendor.name || 'N/A'}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                    {finding.type}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span
                      className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getSeverityColor(
                        finding.severity
                      )}`}
                    >
                      {finding.severity}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-slate-900">
                    ${finding.dollarAmount.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span
                      className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getStatusColor(
                        finding.status
                      )}`}
                    >
                      {finding.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                    {finding.createdAt.toLocaleDateString()}
                  </td>
                </tr>
              ))}
              {recentFindings.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-sm text-slate-500">
                    No findings yet. Upload invoices to start auditing.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
