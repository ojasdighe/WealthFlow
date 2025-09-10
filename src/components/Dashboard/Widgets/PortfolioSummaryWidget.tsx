import React from 'react';
import { DashboardWidget } from '../../../types';
import { PieChart, TrendingUp, TrendingDown, DollarSign } from 'lucide-react';

interface PortfolioSummaryWidgetProps {
  widget: DashboardWidget;
}

export default function PortfolioSummaryWidget({ widget }: PortfolioSummaryWidgetProps) {
  // Mock data - in real app, this would come from API
  const data = {
    totalValue: 2847500,
    totalReturns: 284750,
    returnsPercentage: 11.15,
    clientCount: 47,
    portfolioCount: 73
  };

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <PieChart className="h-5 w-5 text-blue-600" />
      </div>
      
      <div className="space-y-4">
        <div>
          <div className="flex items-center space-x-2">
            <DollarSign className="h-4 w-4 text-green-600" />
            <span className="text-sm text-gray-600">Total AUM</span>
          </div>
          <p className="text-2xl font-bold text-gray-900">
            ₹{(data.totalValue / 100000).toFixed(1)}L
          </p>
        </div>
        
        <div>
          <div className="flex items-center space-x-2">
            {data.returnsPercentage >= 0 ? (
              <TrendingUp className="h-4 w-4 text-green-600" />
            ) : (
              <TrendingDown className="h-4 w-4 text-red-600" />
            )}
            <span className="text-sm text-gray-600">Total Returns</span>
          </div>
          <div className="flex items-center space-x-2">
            <p className="text-lg font-semibold text-gray-900">
              ₹{(data.totalReturns / 100000).toFixed(1)}L
            </p>
            <span className={`text-sm font-medium ${
              data.returnsPercentage >= 0 ? 'text-green-600' : 'text-red-600'
            }`}>
              ({data.returnsPercentage > 0 ? '+' : ''}{data.returnsPercentage}%)
            </span>
          </div>
        </div>
        
        <div className="grid grid-cols-2 gap-4 pt-2 border-t border-gray-100">
          <div className="text-center">
            <p className="text-2xl font-bold text-blue-600">{data.clientCount}</p>
            <p className="text-xs text-gray-600">Active Clients</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-purple-600">{data.portfolioCount}</p>
            <p className="text-xs text-gray-600">Portfolios</p>
          </div>
        </div>
      </div>
    </div>
  );
}