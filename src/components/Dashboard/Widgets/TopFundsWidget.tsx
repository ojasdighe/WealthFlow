import React from 'react';
import { DashboardWidget } from '../../../types';
import { TrendingUp, Star } from 'lucide-react';

interface TopFundsWidgetProps {
  widget: DashboardWidget;
}

export default function TopFundsWidget({ widget }: TopFundsWidgetProps) {
  // Mock top performing funds data
  const topFunds = [
    {
      id: '1',
      name: 'HDFC Small Cap Fund',
      category: 'Small Cap',
      returns1Y: 18.5,
      returns3Y: 15.2,
      rating: 4
    },
    {
      id: '2',
      name: 'Axis Bluechip Fund',
      category: 'Large Cap',
      returns1Y: 14.8,
      returns3Y: 12.9,
      rating: 5
    },
    {
      id: '3',
      name: 'SBI Technology Fund',
      category: 'Sectoral',
      returns1Y: 22.3,
      returns3Y: 19.1,
      rating: 4
    }
  ];

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <TrendingUp className="h-5 w-5 text-green-600" />
      </div>
      
      <div className="space-y-3">
        {topFunds.map((fund, index) => (
          <div key={fund.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors">
            <div className="flex-1">
              <div className="flex items-center space-x-2">
                <span className="text-sm font-medium text-blue-600">#{index + 1}</span>
                <p className="text-sm font-semibold text-gray-900 truncate">{fund.name}</p>
              </div>
              <div className="flex items-center space-x-2 mt-1">
                <span className="text-xs text-gray-500">{fund.category}</span>
                <div className="flex items-center space-x-1">
                  {Array.from({ length: fund.rating }).map((_, i) => (
                    <Star key={i} className="h-3 w-3 fill-yellow-400 text-yellow-400" />
                  ))}
                </div>
              </div>
            </div>
            <div className="text-right">
              <p className="text-sm font-semibold text-green-600">
                {fund.returns1Y > 0 ? '+' : ''}{fund.returns1Y}%
              </p>
              <p className="text-xs text-gray-500">1Y</p>
            </div>
          </div>
        ))}
      </div>
      
      <button className="w-full mt-4 text-sm text-blue-600 hover:text-blue-700 font-medium">
        View All Funds →
      </button>
    </div>
  );
}