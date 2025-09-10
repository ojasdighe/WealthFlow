import React, { useState, useEffect } from 'react';
import { DashboardWidget } from '../types';
import DashboardGrid from '../components/Dashboard/DashboardGrid';
import { Plus, Settings, Download, RefreshCw } from 'lucide-react';

export default function Dashboard() {
  const [widgets, setWidgets] = useState<DashboardWidget[]>([
    {
      id: '1',
      type: 'portfolio-summary',
      title: 'Portfolio Summary',
      size: 'medium',
      position: { x: 0, y: 0, w: 2, h: 1 },
      config: {}
    },
    {
      id: '2',
      type: 'performance-chart',
      title: 'Performance Overview',
      size: 'large',
      position: { x: 2, y: 0, w: 2, h: 2 },
      config: {}
    },
    {
      id: '3',
      type: 'top-funds',
      title: 'Top Performing Funds',
      size: 'small',
      position: { x: 0, y: 1, w: 1, h: 1 },
      config: {}
    },
    {
      id: '4',
      type: 'alerts',
      title: 'Recent Alerts',
      size: 'small',
      position: { x: 1, y: 1, w: 1, h: 1 },
      config: {}
    },
    {
      id: '5',
      type: 'goals',
      title: 'Goal Progress',
      size: 'medium',
      position: { x: 0, y: 2, w: 2, h: 1 },
      config: {}
    },
    {
      id: '6',
      type: 'ai-insights',
      title: 'AI Insights',
      size: 'medium',
      position: { x: 2, y: 2, w: 2, h: 1 },
      config: {}
    }
  ]);

  const [isRefreshing, setIsRefreshing] = useState(false);

  const handleWidgetUpdate = (updatedWidget: DashboardWidget) => {
    setWidgets(widgets.map(w => w.id === updatedWidget.id ? updatedWidget : w));
  };

  const handleRefresh = async () => {
    setIsRefreshing(true);
    // Simulate data refresh
    await new Promise(resolve => setTimeout(resolve, 1500));
    setIsRefreshing(false);
  };

  return (
    <div className="min-h-full bg-gray-50">
      <div className="flex items-center justify-between p-6 bg-white border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">Welcome back! Here's your portfolio overview.</p>
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={handleRefresh}
            disabled={isRefreshing}
            className="flex items-center space-x-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
            <span>{isRefreshing ? 'Refreshing...' : 'Refresh'}</span>
          </button>
          
          <button className="flex items-center space-x-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 focus:border-transparent">
            <Download className="h-4 w-4" />
            <span>Export</span>
          </button>
          
          <button className="flex items-center space-x-2 px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-blue-500 focus:border-transparent">
            <Plus className="h-4 w-4" />
            <span>Add Widget</span>
          </button>
          
          <button className="flex items-center space-x-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent">
            <Settings className="h-4 w-4" />
            <span>Customize</span>
          </button>
        </div>
      </div>

      <DashboardGrid widgets={widgets} onWidgetUpdate={handleWidgetUpdate} />
    </div>
  );
}