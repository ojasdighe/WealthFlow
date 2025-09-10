import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { DashboardWidget } from '../../../types';
import { BarChart3 } from 'lucide-react';

interface PerformanceChartWidgetProps {
  widget: DashboardWidget;
}

export default function PerformanceChartWidget({ widget }: PerformanceChartWidgetProps) {
  // Mock performance data
  const data = [
    { month: 'Jan', portfolio: 2400, benchmark: 2200 },
    { month: 'Feb', portfolio: 2650, benchmark: 2350 },
    { month: 'Mar', portfolio: 2450, benchmark: 2400 },
    { month: 'Apr', portfolio: 2700, benchmark: 2500 },
    { month: 'May', portfolio: 2850, benchmark: 2600 },
    { month: 'Jun', portfolio: 2750, benchmark: 2650 },
  ];

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <BarChart3 className="h-5 w-5 text-blue-600" />
      </div>
      
      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis 
              dataKey="month" 
              stroke="#6b7280" 
              fontSize={12}
              tickLine={false}
            />
            <YAxis 
              stroke="#6b7280" 
              fontSize={12}
              tickLine={false}
              tickFormatter={(value) => `₹${(value / 1000).toFixed(0)}K`}
            />
            <Tooltip 
              formatter={(value: any) => [`₹${(value / 1000).toFixed(0)}K`, '']}
              labelStyle={{ color: '#374151' }}
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
              }}
            />
            <Line 
              type="monotone" 
              dataKey="portfolio" 
              stroke="#3b82f6" 
              strokeWidth={3}
              dot={false}
              name="Portfolio"
            />
            <Line 
              type="monotone" 
              dataKey="benchmark" 
              stroke="#6b7280" 
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={false}
              name="Benchmark"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      
      <div className="flex justify-center space-x-6 mt-4">
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 bg-blue-500 rounded-full"></div>
          <span className="text-sm text-gray-600">Portfolio</span>
        </div>
        <div className="flex items-center space-x-2">
          <div className="w-3 h-3 border-2 border-gray-400 border-dashed rounded-full"></div>
          <span className="text-sm text-gray-600">Benchmark</span>
        </div>
      </div>
    </div>
  );
}