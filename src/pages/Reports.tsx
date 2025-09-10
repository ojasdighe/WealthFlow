import React, { useState } from 'react';
import { FileText, Download, Calendar, Filter, Eye, Share, BarChart3, PieChart, TrendingUp, Loader } from 'lucide-react';
import api from '../utils/api';

interface Report {
  id: string;
  name: string;
  type: 'portfolio' | 'performance' | 'tax' | 'soa' | 'goal' | 'risk';
  client: string;
  generatedAt: string;
  status: 'ready' | 'generating' | 'scheduled';
  size: string;
}

export default function Reports() {
  const [selectedType, setSelectedType] = useState('all');
  const [selectedPeriod, setSelectedPeriod] = useState('all');
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [generatingReports, setGeneratingReports] = useState<Set<string>>(new Set());
  const [generatedReports, setGeneratedReports] = useState<Report[]>([]);

  const reports: Report[] = [
    {
      id: '1',
      name: 'Portfolio Performance Report - Q4 2024',
      type: 'performance',
      client: 'John Smith',
      generatedAt: '2024-01-15',
      status: 'ready',
      size: '2.4 MB'
    },
    {
      id: '2',
      name: 'Tax Optimization Analysis',
      type: 'tax',
      client: 'Sarah Wilson',
      generatedAt: '2024-01-14',
      status: 'ready',
      size: '1.8 MB'
    },
    {
      id: '3',
      name: 'Statement of Account - December 2024',
      type: 'soa',
      client: 'Mike Johnson',
      generatedAt: '2024-01-13',
      status: 'ready',
      size: '3.2 MB'
    },
    {
      id: '4',
      name: 'Goal Progress Report',
      type: 'goal',
      client: 'Emily Davis',
      generatedAt: '2024-01-12',
      status: 'generating',
      size: '-'
    },
    {
      id: '5',
      name: 'Risk Assessment Report',
      type: 'risk',
      client: 'Robert Brown',
      generatedAt: '2024-01-11',
      status: 'ready',
      size: '1.5 MB'
    }
  ];

  const handleGenerateReport = async (templateId: string, parameters: any = {}) => {
    try {
      setGeneratingReports(prev => new Set([...prev, templateId]));
      
      let response;
      
      switch (templateId) {
        case 'fund-analysis':
          if (!parameters.scheme_code) {
            alert('Please provide a fund scheme code');
            return;
          }
          response = await api.post('/reports/generate-fund-report', null, {
            params: { scheme_code: parameters.scheme_code }
          });
          break;
          
        case 'market-insights':
          response = await api.post('/reports/generate-market-report');
          break;
          
        case 'portfolio-analysis':
          if (!parameters.portfolio_id) {
            alert('Please provide a portfolio ID');
            return;
          }
          response = await api.post('/reports/generate-portfolio-report', null, {
            params: { portfolio_id: parameters.portfolio_id }
          });
          break;
          
        default:
          throw new Error('Unknown report type');
      }
      
      const newReport: Report = {
        id: response.data.report_id,
        name: response.data.fund_name || response.data.portfolio_name || 'Market Insights Report',
        type: response.data.report_type,
        client: 'Current User',
        generatedAt: new Date().toISOString().split('T')[0],
        status: 'ready',
        size: '2.1 MB'
      };
      
      setGeneratedReports(prev => [newReport, ...prev]);
      alert('Report generated successfully!');
      
    } catch (error) {
      console.error('Error generating report:', error);
      alert('Failed to generate report. Please try again.');
    } finally {
      setGeneratingReports(prev => {
        const newSet = new Set(prev);
        newSet.delete(templateId);
        return newSet;
      });
    }
  };

  const reportTypes = [
    { value: 'all', label: 'All Reports' },
    { value: 'portfolio', label: 'Portfolio Reports' },
    { value: 'performance', label: 'Performance Reports' },
    { value: 'tax', label: 'Tax Reports' },
    { value: 'soa', label: 'Statement of Account' },
    { value: 'goal', label: 'Goal Reports' },
    { value: 'risk', label: 'Risk Reports' }
  ];

  const reportTemplates = [
    {
      id: 'portfolio-analysis',
      name: 'Portfolio Summary Report',
      description: 'Comprehensive overview of client portfolio holdings and performance',
      icon: PieChart,
      color: 'text-blue-600'
    },
    {
      id: 'fund-analysis',
      name: 'Performance Analysis Report',
      description: 'Detailed performance metrics with benchmark comparison',
      icon: TrendingUp,
      color: 'text-green-600'
    },
    {
      id: 'market-insights',
      name: 'Tax Optimization Report',
      description: 'Tax-saving opportunities and capital gains analysis',
      icon: FileText,
      color: 'text-purple-600'
    },
    {
      id: 'risk-assessment',
      name: 'Goal Tracking Report',
      description: 'Progress tracking for investment goals with projections',
      icon: BarChart3,
      color: 'text-orange-600'
    }
  ];

  const allReports = [...generatedReports, ...reports];
  const filteredReports = allReports.filter(report => {
    const typeMatch = selectedType === 'all' || report.type === selectedType;
    const periodMatch = selectedPeriod === 'all' || 
      (selectedPeriod === 'week' && new Date(report.generatedAt) > new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)) ||
      (selectedPeriod === 'month' && new Date(report.generatedAt) > new Date(Date.now() - 30 * 24 * 60 * 60 * 1000));
    return typeMatch && periodMatch;
  });

  const getReportTypeIcon = (type: string) => {
    switch (type) {
      case 'portfolio': return PieChart;
      case 'performance': return TrendingUp;
      case 'tax': return FileText;
      case 'soa': return BarChart3;
      case 'goal': return BarChart3;
      case 'risk': return FileText;
      default: return FileText;
    }
  };

  const getReportTypeColor = (type: string) => {
    switch (type) {
      case 'portfolio': return 'bg-blue-100 text-blue-800';
      case 'performance': return 'bg-green-100 text-green-800';
      case 'tax': return 'bg-purple-100 text-purple-800';
      case 'soa': return 'bg-orange-100 text-orange-800';
      case 'goal': return 'bg-indigo-100 text-indigo-800';
      case 'risk': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ready': return 'bg-green-100 text-green-800';
      case 'generating': return 'bg-yellow-100 text-yellow-800';
      case 'scheduled': return 'bg-blue-100 text-blue-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <div className="min-h-full bg-gray-50">
      <div className="flex items-center justify-between p-6 bg-white border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Reports & Analytics</h1>
          <p className="text-gray-600 mt-1">Generate and manage professional client reports</p>
        </div>
        
        <button
          onClick={() => setShowGenerateModal(true)}
          className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        >
          <FileText className="h-4 w-4" />
          <span>Generate Report</span>
        </button>
      </div>

      <div className="p-6">
        {/* Filters */}
        <div className="flex items-center space-x-4 mb-6">
          <div className="flex items-center space-x-2">
            <Filter className="h-4 w-4 text-gray-400" />
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              {reportTypes.map((type) => (
                <option key={type.value} value={type.value}>{type.label}</option>
              ))}
            </select>
          </div>
          
          <div className="flex items-center space-x-2">
            <Calendar className="h-4 w-4 text-gray-400" />
            <select
              value={selectedPeriod}
              onChange={(e) => setSelectedPeriod(e.target.value)}
              className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="all">All Time</option>
              <option value="week">Last Week</option>
              <option value="month">Last Month</option>
            </select>
          </div>
        </div>

        {/* Report Templates */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Quick Generate</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {reportTemplates.map((template) => (
              <div
                key={template.id}
                className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center space-x-3 mb-3">
                  <template.icon className={`h-6 w-6 ${template.color}`} />
                  <h3 className="font-semibold text-gray-900">{template.name}</h3>
                </div>
                <p className="text-sm text-gray-600">{template.description}</p>
                <button 
                  onClick={() => {
                    const parameters: any = {};
                    
                    if (template.id === 'fund-analysis') {
                      const schemeCode = prompt('Enter fund scheme code (e.g., 120503):');
                      if (schemeCode) parameters.scheme_code = schemeCode;
                      else return;
                    } else if (template.id === 'portfolio-analysis') {
                      const portfolioId = prompt('Enter portfolio ID:');
                      if (portfolioId) parameters.portfolio_id = portfolioId;
                      else return;
                    }
                    
                    handleGenerateReport(template.id, parameters);
                  }}
                  disabled={generatingReports.has(template.id)}
                  className="mt-4 w-full px-4 py-2 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
                >
                  {generatingReports.has(template.id) ? (
                    <>
                      <Loader className="h-4 w-4 animate-spin" />
                      <span>Generating...</span>
                    </>
                  ) : (
                    <span>Generate Now</span>
                  )}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Reports List */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">Recent Reports</h2>
          </div>
          
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Report
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Client
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Generated
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Size
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {filteredReports.map((report) => {
                  const IconComponent = getReportTypeIcon(report.type);
                  return (
                    <tr key={report.id} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <IconComponent className="h-5 w-5 text-gray-400 mr-3" />
                          <div>
                            <div className="text-sm font-medium text-gray-900">{report.name}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getReportTypeColor(report.type)}`}>
                          {report.type}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {report.client}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {new Date(report.generatedAt).toLocaleDateString()}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getStatusColor(report.status)}`}>
                          {report.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {report.size}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                        <div className="flex items-center justify-end space-x-2">
                          {report.status === 'ready' && (
                            <>
                              <button className="text-blue-600 hover:text-blue-900">
                                <Eye className="h-4 w-4" />
                              </button>
                              <button className="text-green-600 hover:text-green-900">
                                <Download className="h-4 w-4" />
                              </button>
                              <button className="text-gray-600 hover:text-gray-900">
                                <Share className="h-4 w-4" />
                              </button>
                            </>
                          )}
                          {report.status === 'generating' && (
                            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {filteredReports.length === 0 && (
          <div className="text-center py-12">
            <FileText className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No reports found</h3>
            <p className="mt-1 text-sm text-gray-500">
              Try adjusting your filters or generate a new report.
            </p>
          </div>
        )}

        {/* Report Statistics */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center">
              <FileText className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Total Reports</p>
                <p className="text-2xl font-bold text-gray-900">{reports.length}</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center">
              <Download className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Downloads This Month</p>
                <p className="text-2xl font-bold text-gray-900">47</p>
              </div>
            </div>
          </div>
          
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
            <div className="flex items-center">
              <Calendar className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Scheduled Reports</p>
                <p className="text-2xl font-bold text-gray-900">12</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}