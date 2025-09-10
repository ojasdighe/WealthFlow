import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, BarChart3, PieChart, Calendar, Download } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart as RechartsPieChart, Cell, BarChart, Bar, Pie } from 'recharts';

export default function Performance() {
  const [selectedPeriod, setSelectedPeriod] = useState('1Y');
  const [selectedClient, setSelectedClient] = useState('all');

  // Mock performance data
  const performanceData = [
    { month: 'Jan', portfolio: 2400, benchmark: 2200, returns: 8.5 },
    { month: 'Feb', portfolio: 2650, benchmark: 2350, returns: 12.3 },
    { month: 'Mar', portfolio: 2450, benchmark: 2400, returns: 2.1 },
    { month: 'Apr', portfolio: 2700, benchmark: 2500, returns: 8.0 },
    { month: 'May', portfolio: 2850, benchmark: 2600, returns: 9.6 },
    { month: 'Jun', portfolio: 2750, benchmark: 2650, returns: 3.8 },
    { month: 'Jul', portfolio: 2900, benchmark: 2700, returns: 7.4 },
    { month: 'Aug', portfolio: 3100, benchmark: 2800, returns: 10.7 },
    { month: 'Sep', portfolio: 2950, benchmark: 2750, returns: 7.3 },
    { month: 'Oct', portfolio: 3200, benchmark: 2900, returns: 10.3 },
    { month: 'Nov', portfolio: 3350, benchmark: 3000, returns: 11.7 },
    { month: 'Dec', portfolio: 3500, benchmark: 3100, returns: 12.9 }
  ];

  const allocationData = [
    { name: 'Large Cap', value: 40, color: '#3b82f6' },
    { name: 'Mid Cap', value: 25, color: '#10b981' },
    { name: 'Small Cap', value: 15, color: '#f59e0b' },
    { name: 'Debt', value: 15, color: '#8b5cf6' },
    { name: 'Others', value: 5, color: '#ef4444' }
  ];

  const topPerformers = [
    { name: 'HDFC Small Cap Fund', returns: 18.5, allocation: 8.2 },
    { name: 'Axis Bluechip Fund', returns: 14.8, allocation: 12.5 },
    { name: 'SBI Technology Fund', returns: 22.3, allocation: 6.1 },
    { name: 'ICICI Prudential Value Fund', returns: 16.2, allocation: 9.8 },
    { name: 'Kotak Emerging Equity', returns: 19.1, allocation: 7.3 }
  ];

  const clients = [
    { id: 'all', name: 'All Clients' },
    { id: '1', name: 'John Smith' },
    { id: '2', name: 'Sarah Wilson' },
    { id: '3', name: 'Mike Johnson' },
    { id: '4', name: 'Emily Davis' }
  ];

  const periods = ['1M', '3M', '6M', '1Y', '3Y', '5Y'];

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
    <div className="min-h-full bg-gray-50">
      <div className="flex items-center justify-between p-6 bg-white border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Performance Analytics</h1>
          <p className="text-gray-600 mt-1">Comprehensive portfolio performance analysis and benchmarking</p>
        </div>
        
        <div className="flex items-center space-x-3">
          <select
            value={selectedClient}
            onChange={(e) => setSelectedClient(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            {clients.map((client) => (
              <option key={client.id} value={client.id}>{client.name}</option>
            ))}
          </select>
          
          <div className="flex items-center space-x-1 bg-gray-100 rounded-lg p-1">
            {periods.map((period) => (
              <button
                key={period}
                onClick={() => setSelectedPeriod(period)}
                className={`px-3 py-1 text-sm font-medium rounded-md transition-colors ${
                  selectedPeriod === period
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                {period}
              </button>
            ))}
          </div>
          
          <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
            <Download className="h-4 w-4" />
            <span>Export Report</span>
          </button>
        </div>
      </div>

      <div className="p-6">
        {/* Key Metrics */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Total Returns</p>
                <p className="text-2xl font-bold text-green-600">+12.9%</p>
                <p className="text-sm text-gray-500 mt-1">vs 8.7% benchmark</p>
              </div>
              <TrendingUp className="h-8 w-8 text-green-600" />
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Alpha Generated</p>
                <p className="text-2xl font-bold text-blue-600">+4.2%</p>
                <p className="text-sm text-gray-500 mt-1">Outperformance</p>
              </div>
              <BarChart3 className="h-8 w-8 text-blue-600" />
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Sharpe Ratio</p>
                <p className="text-2xl font-bold text-purple-600">1.24</p>
                <p className="text-sm text-gray-500 mt-1">Risk-adjusted returns</p>
              </div>
              <TrendingUp className="h-8 w-8 text-purple-600" />
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-600">Max Drawdown</p>
                <p className="text-2xl font-bold text-red-600">-8.3%</p>
                <p className="text-sm text-gray-500 mt-1">Peak to trough</p>
              </div>
              <TrendingDown className="h-8 w-8 text-red-600" />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Performance Chart */}
          <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold text-gray-900">Portfolio vs Benchmark Performance</h3>
              <div className="flex items-center space-x-4">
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
            
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={performanceData}>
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
                    formatter={(value: number, name: string) => [
                      `₹${(value / 1000).toFixed(0)}K`, 
                      name === 'portfolio' ? 'Portfolio' : 'Benchmark'
                    ]}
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
                  />
                  <Line 
                    type="monotone" 
                    dataKey="benchmark" 
                    stroke="#6b7280" 
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Asset Allocation */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">Asset Allocation</h3>
            
            <div className="h-48 mb-6">
              <ResponsiveContainer width="100%" height="100%">
                <RechartsPieChart>
                  <Pie
                    data={allocationData}
                    cx="50%"
                    cy="50%"
                    innerRadius={40}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {allocationData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => [`${value}%`, 'Allocation']} />
                </RechartsPieChart>
              </ResponsiveContainer>
            </div>
            
            <div className="space-y-3">
              {allocationData.map((item) => (
                <div key={item.name} className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <div 
                      className="w-3 h-3 rounded-full" 
                      style={{ backgroundColor: item.color }}
                    ></div>
                    <span className="text-sm text-gray-700">{item.name}</span>
                  </div>
                  <span className="text-sm font-medium text-gray-900">{item.value}%</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Top Performers and Returns Analysis */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
          {/* Top Performing Funds */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">Top Performing Funds</h3>
            
            <div className="space-y-4">
              {topPerformers.map((fund, index) => (
                <div key={index} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <span className="text-sm font-medium text-blue-600">#{index + 1}</span>
                      <p className="text-sm font-semibold text-gray-900 truncate">{fund.name}</p>
                    </div>
                    <p className="text-xs text-gray-500 mt-1">{fund.allocation}% of portfolio</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-green-600">
                      +{fund.returns}%
                    </p>
                    <p className="text-xs text-gray-500">1Y Returns</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Monthly Returns */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-6">Monthly Returns Distribution</h3>
            
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={performanceData.slice(-6)}>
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
                    tickFormatter={(value) => `${value}%`}
                  />
                  <Tooltip 
                    formatter={(value: number) => [`${value}%`, 'Returns']}
                    labelStyle={{ color: '#374151' }}
                    contentStyle={{
                      backgroundColor: 'white',
                      border: '1px solid #e5e7eb',
                      borderRadius: '8px',
                      boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                    }}
                  />
                  <Bar 
                    dataKey="returns" 
                    fill="#3b82f6"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Performance Attribution */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mt-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-6">Performance Attribution Analysis</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <p className="text-2xl font-bold text-blue-600">+6.2%</p>
              <p className="text-sm text-blue-800 font-medium">Asset Allocation</p>
              <p className="text-xs text-gray-600 mt-1">Strategic allocation impact</p>
            </div>
            
            <div className="text-center p-4 bg-green-50 rounded-lg">
              <p className="text-2xl font-bold text-green-600">+4.8%</p>
              <p className="text-sm text-green-800 font-medium">Security Selection</p>
              <p className="text-xs text-gray-600 mt-1">Fund picking contribution</p>
            </div>
            
            <div className="text-center p-4 bg-purple-50 rounded-lg">
              <p className="text-2xl font-bold text-purple-600">+1.9%</p>
              <p className="text-sm text-purple-800 font-medium">Market Timing</p>
              <p className="text-xs text-gray-600 mt-1">Tactical adjustments</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}