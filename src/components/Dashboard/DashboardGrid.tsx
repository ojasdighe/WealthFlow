import React, { useState } from 'react';
import { DashboardWidget } from '../../types';
import PortfolioSummaryWidget from './Widgets/PortfolioSummaryWidget';
import PerformanceChartWidget from './Widgets/PerformanceChartWidget';
import TopFundsWidget from './Widgets/TopFundsWidget';
import AlertsWidget from './Widgets/AlertsWidget';
import GoalsWidget from './Widgets/GoalsWidget';
import AIInsightsWidget from './Widgets/AIInsightsWidget';

interface DashboardGridProps {
  widgets: DashboardWidget[];
  onWidgetUpdate: (widget: DashboardWidget) => void;
}

export default function DashboardGrid({ widgets, onWidgetUpdate }: DashboardGridProps) {
  const [draggedWidget, setDraggedWidget] = useState<string | null>(null);

  const renderWidget = (widget: DashboardWidget) => {
    switch (widget.type) {
      case 'portfolio-summary':
        return <PortfolioSummaryWidget key={widget.id} widget={widget} />;
      case 'performance-chart':
        return <PerformanceChartWidget key={widget.id} widget={widget} />;
      case 'top-funds':
        return <TopFundsWidget key={widget.id} widget={widget} />;
      case 'alerts':
        return <AlertsWidget key={widget.id} widget={widget} />;
      case 'goals':
        return <GoalsWidget key={widget.id} widget={widget} />;
      case 'ai-insights':
        return <AIInsightsWidget key={widget.id} widget={widget} />;
      default:
        return null;
    }
  };

  const getWidgetSize = (size: string) => {
    switch (size) {
      case 'small':
        return 'col-span-1 row-span-1';
      case 'medium':
        return 'col-span-2 row-span-1';
      case 'large':
        return 'col-span-2 row-span-2';
      default:
        return 'col-span-1 row-span-1';
    }
  };

  return (
    <div className="grid grid-cols-4 gap-6 auto-rows-[200px] p-6">
      {widgets.map((widget) => (
        <div
          key={widget.id}
          className={`${getWidgetSize(widget.size)} transition-all duration-200 hover:scale-[1.02]`}
          draggable
          onDragStart={() => setDraggedWidget(widget.id)}
          onDragEnd={() => setDraggedWidget(null)}
        >
          {renderWidget(widget)}
        </div>
      ))}
    </div>
  );
}