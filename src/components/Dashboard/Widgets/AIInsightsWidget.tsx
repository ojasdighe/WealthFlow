import React from 'react';
import { DashboardWidget } from '../../../types';
import { Brain, Sparkles, TrendingUp, AlertCircle } from 'lucide-react';

interface AIInsightsWidgetProps {
  widget: DashboardWidget;
}

export default function AIInsightsWidget({ widget }: AIInsightsWidgetProps) {
  // Mock AI insights data
  const insights = [
    {
      id: '1',
      type: 'recommendation',
      title: 'Portfolio Optimization Opportunity',
      content: 'Based on market analysis, consider reducing exposure to mid-cap funds by 5% and increasing large-cap allocation.',
      confidence: 87,
      icon: TrendingUp,
      color: 'text-green-600'
    },
    {
      id: '2',
      type: 'prediction',
      title: 'Market Sentiment Analysis',
      content: 'Technology sector showing strong positive sentiment. Expected 12% growth in next quarter.',
      confidence: 73,
      icon: Brain,
      color: 'text-blue-600'
    },
    {
      id: '3',
      type: 'alert',
      title: 'Risk Assessment Update',
      content: 'Client risk profile suggests reviewing high-volatility fund positions.',
      confidence: 91,
      icon: AlertCircle,
      color: 'text-yellow-600'
    }
  ];

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 h-full">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900">{widget.title}</h3>
        <div className="flex items-center space-x-1">
          <Sparkles className="h-4 w-4 text-yellow-500" />
          <Brain className="h-5 w-5 text-purple-600" />
        </div>
      </div>
      
      <div className="space-y-3">
        {insights.map((insight) => (
          <div key={insight.id} className="p-3 bg-gradient-to-r from-purple-50 to-blue-50 rounded-lg border border-purple-100">
            <div className="flex items-start space-x-3">
              <insight.icon className={`h-4 w-4 mt-0.5 ${insight.color}`} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-gray-900 mb-1">{insight.title}</p>
                <p className="text-xs text-gray-700 mb-2 line-clamp-2">{insight.content}</p>
                <div className="flex items-center justify-between">
                  <span className="text-xs text-purple-600 font-medium capitalize">{insight.type}</span>
                  <div className="flex items-center space-x-1">
                    <div className="w-2 h-2 bg-green-400 rounded-full"></div>
                    <span className="text-xs text-gray-600">{insight.confidence}% confident</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      <button className="w-full mt-4 text-sm text-purple-600 hover:text-purple-700 font-medium">
        View AI Dashboard →
      </button>
    </div>
  );
}