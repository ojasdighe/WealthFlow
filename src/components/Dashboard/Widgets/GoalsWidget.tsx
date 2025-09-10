import React from 'react';
import { DashboardWidget } from '../../../types';
import { Target, TrendingUp } from 'lucide-react';

interface GoalsWidgetProps {
  widget: DashboardWidget;
}

export default function GoalsWidget({ widget }: GoalsWidgetProps) {
  // Mock goals data
  const goals = [
    {
      id: '1',
      name: 'Retirement Planning',
      client: 'John Smith',
      targetAmount: 50000000,
      currentAmount: 15750000,
      progress: 31.5,
      targetDate: '2045-12-31',
      onTrack: true
    },
    {
      id: '2',
      name: "Child's Education",
      client: 'Sarah Wilson',
      targetAmount: 2500000,
      currentAmount: 850000,
      progress: 34,
      targetDate: '2030-06-15',
      onTrack: true
    },
    {
      id: '3',
      name: 'Home Purchase',
      client: 'Mike Johnson',
      targetAmount: 8000000,
      currentAmount: 1800000,
      progress: 22.5,
      targetDate: '2028-03-31',
      onTrack: false
    }
  ];

  const formatCurrency = (amount: number) => {
    if (amount >= 10000000) {
      return `₹${(amount / 10000000).toFixed(1)}Cr`;
    } else if (amount >= 100000) {
      return `₹${(amount / 100000).toFixed(1)}L`;
    } else {
      return `₹${(amount / 1000).toFixed(0)}K`;
    }
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <Target className="h-5 w-5 text-purple-600" />
      </div>
      
      <div className="space-y-4">
        {goals.map((goal) => (
          <div key={goal.id} className="p-3 border border-gray-100 rounded-lg hover:bg-gray-50 transition-colors">
            <div className="flex items-center justify-between mb-2">
              <p className="text-sm font-medium text-gray-900 truncate">{goal.name}</p>
              <div className="flex items-center space-x-1">
                <TrendingUp className={`h-3 w-3 ${goal.onTrack ? 'text-green-500' : 'text-red-500'}`} />
                <span className={`text-xs font-medium ${goal.onTrack ? 'text-green-600' : 'text-red-600'}`}>
                  {goal.onTrack ? 'On Track' : 'Behind'}
                </span>
              </div>
            </div>
            
            <div className="mb-2">
              <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                <span>{formatCurrency(goal.currentAmount)}</span>
                <span>{formatCurrency(goal.targetAmount)}</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className={`h-2 rounded-full transition-all ${
                    goal.onTrack ? 'bg-green-500' : 'bg-red-500'
                  }`}
                  style={{ width: `${Math.min(goal.progress, 100)}%` }}
                ></div>
              </div>
            </div>
            
            <div className="flex items-center justify-between">
              <span className="text-xs text-blue-600 font-medium">{goal.client}</span>
              <span className="text-xs text-gray-500">{goal.progress}% Complete</span>
            </div>
          </div>
        ))}
      </div>
      
      <button className="w-full mt-4 text-sm text-blue-600 hover:text-blue-700 font-medium">
        Manage Goals →
      </button>
    </div>
  );
}