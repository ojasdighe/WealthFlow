import React from 'react';
import { DashboardWidget } from '../../../types';
import { Bell, AlertTriangle, Info, CheckCircle } from 'lucide-react';

interface AlertsWidgetProps {
  widget: DashboardWidget;
}

export default function AlertsWidget({ widget }: AlertsWidgetProps) {
  // Mock alerts data
  const alerts = [
    {
      id: '1',
      type: 'critical',
      title: 'Portfolio Rebalancing Due',
      message: 'Client portfolio allocation has drifted 15% from target',
      time: '2 hours ago',
      client: 'John Smith'
    },
    {
      id: '2',
      type: 'warning',
      title: 'High Expense Ratio Fund',
      message: 'Fund expense ratio exceeded 2.5%',
      time: '4 hours ago',
      client: 'Sarah Wilson'
    },
    {
      id: '3',
      type: 'info',
      title: 'Goal Achievement Alert',
      message: 'Retirement goal 85% completed',
      time: '1 day ago',
      client: 'Mike Johnson'
    }
  ];

  const getAlertIcon = (type: string) => {
    switch (type) {
      case 'critical':
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      case 'warning':
        return <Bell className="h-4 w-4 text-yellow-500" />;
      case 'success':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      default:
        return <Info className="h-4 w-4 text-blue-500" />;
    }
  };

  const getAlertBorderColor = (type: string) => {
    switch (type) {
      case 'critical':
        return 'border-l-red-500';
      case 'warning':
        return 'border-l-yellow-500';
      case 'success':
        return 'border-l-green-500';
      default:
        return 'border-l-blue-500';
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <Bell className="h-5 w-5 text-red-500" />
      </div>
      
      <div className="space-y-3">
        {alerts.map((alert) => (
          <div key={alert.id} className={`border-l-4 ${getAlertBorderColor(alert.type)} bg-gray-50 p-3 rounded-r-lg`}>
            <div className="flex items-start space-x-3">
              {getAlertIcon(alert.type)}
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900">{alert.title}</p>
                <p className="text-xs text-gray-600 mt-1 truncate">{alert.message}</p>
                <div className="flex items-center justify-between mt-2">
                  <span className="text-xs text-blue-600 font-medium">{alert.client}</span>
                  <span className="text-xs text-gray-500">{alert.time}</span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      <button className="w-full mt-4 text-sm text-blue-600 hover:text-blue-700 font-medium">
        View All Alerts →
      </button>
    </div>
  );
}