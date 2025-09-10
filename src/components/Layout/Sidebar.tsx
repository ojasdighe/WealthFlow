import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Home,
  Users,
  PieChart,
  TrendingUp,
  Search,
  FileText,
  Bell,
  Newspaper,
  Target,
  Settings,
  BarChart3,
  Brain,
  Activity,
  Monitor,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

const navigation = [
  { name: 'Dashboard', href: '/', icon: Home },
  { name: 'Clients', href: '/clients', icon: Users },
  { name: 'Portfolios', href: '/portfolios', icon: PieChart },
  { name: 'Stock Analysis', href: '/stock-analysis', icon: Activity },
  { name: 'Global Markets', href: '/trading-dashboard', icon: Monitor },
  { name: 'Fund Analysis', href: '/funds', icon: Search },
  { name: 'Performance', href: '/performance', icon: TrendingUp },
  { name: 'Goals', href: '/goals', icon: Target },
  { name: 'Financial News', href: '/news', icon: Newspaper },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'AI Insights', href: '/insights', icon: Brain },
  { name: 'Analytics', href: '/analytics', icon: BarChart3 },
  { name: 'Alerts', href: '/alerts', icon: Bell },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export default function Sidebar() {
  const location = useLocation();
  const { user } = useAuth();

  return (
    <div className="flex h-full w-64 flex-col bg-white shadow-lg">
      <div className="flex h-16 items-center justify-center border-b border-gray-200 px-6">
        <div className="flex items-center space-x-2">
          <TrendingUp className="h-8 w-8 text-blue-600" />
          <span className="text-xl font-bold text-gray-900">WealthFlow</span>
        </div>
      </div>
      
      <nav className="flex-1 space-y-1 px-3 py-4">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href;
          return (
            <Link
              key={item.name}
              to={item.href}
              className={`
                group flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-all duration-200
                ${
                  isActive
                    ? 'bg-blue-50 text-blue-700 border-r-2 border-blue-700'
                    : 'text-gray-700 hover:bg-gray-50 hover:text-blue-600'
                }
              `}
            >
              <item.icon
                className={`mr-3 h-5 w-5 transition-colors ${
                  isActive ? 'text-blue-600' : 'text-gray-400 group-hover:text-blue-600'
                }`}
              />
              {item.name}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-gray-200 p-4">
        <div className="flex items-center space-x-3">
          <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
            <span className="text-blue-600 font-semibold">
              {user?.name.split(' ').map((n: string) => n[0]).join('').toUpperCase()}
            </span>
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">{user?.name}</p>
            <p className="text-xs text-gray-500 capitalize">{user?.role}</p>
          </div>
        </div>
      </div>
    </div>
  );
}