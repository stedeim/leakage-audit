'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  FileText, 
  FileCheck, 
  Building2, 
  Users, 
  AlertTriangle,
  Settings,
  TrendingUp
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Findings', href: '/dashboard/findings', icon: AlertTriangle },
  { name: 'Invoices', href: '/dashboard/invoices', icon: FileText },
  { name: 'Contracts', href: '/dashboard/contracts', icon: FileCheck },
  { name: 'Vendors', href: '/dashboard/vendors', icon: Building2 },
  { name: 'Properties', href: '/dashboard/properties', icon: Users },
  { name: 'Reports', href: '/dashboard/reports', icon: TrendingUp },
  { name: 'Settings', href: '/dashboard/settings', icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <div className="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col">
      <div className="flex flex-col flex-grow bg-slate-900 pt-5 pb-4 overflow-y-auto">
        <div className="flex items-center flex-shrink-0 px-6">
          <h1 className="text-2xl font-bold text-white">LeakageAudit</h1>
        </div>
        <nav className="mt-8 flex-1 flex flex-col px-3 space-y-1">
          {navigation.map((item) => {
            const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
            const Icon = item.icon;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={`
                  group flex items-center px-3 py-3 text-sm font-medium rounded-lg transition-colors
                  ${isActive
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                  }
                `}
              >
                <Icon className={`mr-3 h-5 w-5 flex-shrink-0`} />
                {item.name}
              </Link>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
