import React, { useEffect, useRef, memo, useState, useCallback } from 'react';

// Create a generic TradingView widget component
const TradingViewWidget = memo(({ 
  scriptSrc, 
  config, 
  containerId 
}: { 
  scriptSrc: string; 
  config: string; 
  containerId: string;
}) => {
  const container = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let script: HTMLScriptElement | null = null;
    
    if (container.current) {
      // Clear container
      container.current.innerHTML = '<div class="tradingview-widget-container__widget" style="height: 100%; width: 100%;"></div>';
      
      // Create and append script
      script = document.createElement("script");
      script.src = scriptSrc;
      script.type = "text/javascript";
      script.async = true;
      script.innerHTML = config;
      script.id = `tv-script-${containerId}`;
      
      container.current.appendChild(script);
    }

    return () => {
      if (script && script.parentNode) {
        script.parentNode.removeChild(script);
      }
    };
  }, [scriptSrc, config, containerId]);

  return (
    <div className="tradingview-widget-container h-full w-full" ref={container}>
      <div className="tradingview-widget-container__widget" style={{ height: '100%', width: '100%' }}></div>
    </div>
  );
});

// Ticker Tape Component (Always visible)
const TickerTapeWidget = memo(() => (
  <TradingViewWidget
    scriptSrc="https://s3.tradingview.com/external-embedding/embed-widget-ticker-tape.js"
    containerId="ticker-tape"
    config={`{
      "symbols": [
        {"proName": "FOREXCOM:SPXUSD", "title": "S&P 500 Index"},
        {"proName": "FOREXCOM:NSXUSD", "title": "US 100 Cash CFD"},
        {"proName": "FX_IDC:EURUSD", "title": "EUR to USD"},
        {"proName": "BITSTAMP:BTCUSD", "title": "Bitcoin"},
        {"proName": "BITSTAMP:ETHUSD", "title": "Ethereum"}
      ],
      "colorTheme": "light",
      "locale": "en",
      "isTransparent": false,
      "showSymbolLogo": true,
      "displayMode": "adaptive"
    }`}
  />
));

// Widget configurations
const widgetConfigs = {
  'advanced-chart': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js",
    config: `{
      "allow_symbol_change": true,
      "calendar": false,
      "details": false,
      "hide_side_toolbar": true,
      "hide_top_toolbar": false,
      "hide_legend": false,
      "hide_volume": false,
      "hotlist": false,
      "interval": "D",
      "locale": "en",
      "save_image": true,
      "style": "1",
      "symbol": "NASDAQ:AAPL",
      "theme": "light",
      "timezone": "Etc/UTC",
      "backgroundColor": "#ffffff",
      "gridColor": "rgba(46, 46, 46, 0.06)",
      "watchlist": [],
      "withdateranges": false,
      "compareSymbols": [],
      "studies": [],
      "autosize": true
    }`
  },
  'market-overview': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-market-overview.js",
    config: `{
      "colorTheme": "light",
      "dateRange": "1D",
      "locale": "en",
      "isTransparent": false,
      "showFloatingTooltip": false,
      "plotLineColorGrowing": "rgba(41, 98, 255, 1)",
      "plotLineColorFalling": "rgba(41, 98, 255, 1)",
      "gridLineColor": "rgba(240, 243, 250, 0)",
      "scaleFontColor": "#0F0F0F",
      "belowLineFillColorGrowing": "rgba(41, 98, 255, 0.12)",
      "belowLineFillColorFalling": "rgba(41, 98, 255, 0.12)",
      "belowLineFillColorGrowingBottom": "rgba(41, 98, 255, 0)",
      "belowLineFillColorFallingBottom": "rgba(41, 98, 255, 0)",
      "symbolActiveColor": "rgba(41, 98, 255, 0.12)",
      "tabs": [{
        "title": "Indices",
        "symbols": [
          {"s": "FOREXCOM:SPXUSD", "d": "S&P 500 Index"},
          {"s": "FOREXCOM:NSXUSD", "d": "US 100 Cash CFD"},
          {"s": "FOREXCOM:DJI", "d": "Dow Jones Industrial Average Index"},
          {"s": "INDEX:NKY", "d": "Japan 225"},
          {"s": "INDEX:DEU40", "d": "DAX Index"},
          {"s": "FOREXCOM:UKXGBP", "d": "FTSE 100 Index"}
        ]
      }],
      "width": "100%",
      "height": "100%",
      "showSymbolLogo": true,
      "showChart": true
    }`
  },
  'stock-market': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-hotlists.js",
    config: `{
      "exchange": "US",
      "colorTheme": "light",
      "dateRange": "1D",
      "showChart": true,
      "locale": "en",
      "isTransparent": false,
      "showSymbolLogo": false,
      "showFloatingTooltip": false,
      "plotLineColorGrowing": "rgba(41, 98, 255, 1)",
      "plotLineColorFalling": "rgba(41, 98, 255, 1)",
      "gridLineColor": "rgba(240, 243, 250, 0)",
      "scaleFontColor": "#0F0F0F",
      "belowLineFillColorGrowing": "rgba(41, 98, 255, 0.12)",
      "belowLineFillColorFalling": "rgba(41, 98, 255, 0.12)",
      "belowLineFillColorGrowingBottom": "rgba(41, 98, 255, 0)",
      "belowLineFillColorFallingBottom": "rgba(41, 98, 255, 0)",
      "symbolActiveColor": "rgba(41, 98, 255, 0.12)",
      "width": "100%",
      "height": "100%"
    }`
  },
  'Forex': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-screener.js",
    config: `{
      "market": "forex",
      "showToolbar": true,
      "defaultColumn": "overview",
      "defaultScreen": "general",
      "isTransparent": false,
      "locale": "en",
      "colorTheme": "light",
      "width": "100%",
      "height": "100%"
    }`
  },
  'crypto-market': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-screener.js",
    config: `{
      "defaultColumn": "overview",
      "screener_type": "crypto_mkt",
      "displayCurrency": "USD",
      "colorTheme": "light",
      "isTransparent": false,
      "locale": "en",
      "width": "100%",
      "height": "100%"
    }`
  },
  'top-stories': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-timeline.js",
    config: `{
      "displayMode": "regular",
      "feedMode": "all_symbols",
      "colorTheme": "light",
      "isTransparent": false,
      "locale": "en",
      "width": "100%",
      "height": "100%"
    }`
  },
  'economic-calendar': {
    scriptSrc: "https://s3.tradingview.com/external-embedding/embed-widget-events.js",
    config: `{
      "colorTheme": "light",
      "isTransparent": false,
      "locale": "en",
      "countryFilter": "",
      "importanceFilter": "-1,0,1",
      "width": "100%",
      "height": "100%"
    }`
  }
};

// Widget tile data
const widgets = [
  {
    id: 'advanced-chart',
    title: 'Advanced Real-Time Chart',
    description: 'Interactive chart with advanced tools',
    icon: '📈'
  },
  {
    id: 'market-overview',
    title: 'Market Overview',
    description: 'Multi-market dashboard',
    icon: '🌍'
  },
  {
    id: 'stock-market',
    title: 'Stock Market',
    description: 'US stock market hotlists',
    icon: '📋'
  },
  {
    id: 'Forex',
    title: 'Forex Screener',
    description: 'Filter and screen Forex pairs',
    icon: '🔍'
  },
  {
    id: 'crypto-market',
    title: 'Cryptocurrency Market',
    description: 'Crypto market overview',
    icon: '₿'
  },
  {
    id: 'top-stories',
    title: 'Top Stories',
    description: 'Latest market news',
    icon: '📰'
  },
  {
    id: 'economic-calendar',
    title: 'Economic Calendar',
    description: 'Important economic events',
    icon: '📅'
  }
];

// Main Dashboard Component
const GlobalMarkets: React.FC = () => {
  const [selectedWidget, setSelectedWidget] = useState<string | null>(null);

  const handleWidgetClick = useCallback((widgetId: string) => {
    setSelectedWidget(current => current === widgetId ? null : widgetId);
  }, []);

  const handleBackToGrid = useCallback(() => {
    setSelectedWidget(null);
  }, []);

  const selectedWidgetConfig = selectedWidget ? widgetConfigs[selectedWidget as keyof typeof widgetConfigs] : null;
  const selectedWidgetData = selectedWidget ? widgets.find(w => w.id === selectedWidget) : null;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <h1 className="text-3xl font-bold text-gray-800 text-center">
            Global Markets Dashboard
          </h1>
          <h4 className="text-center">Powered by TradingView</h4>
        </div>
      </div>

      {/* Ticker Tape - Always visible */}
      <div className="bg-white shadow-sm border-b">
        <TickerTapeWidget />
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-4 py-8">
        {selectedWidget && selectedWidgetConfig && selectedWidgetData ? (
          /* Selected Widget View */
          <div className="space-y-4">
            <div className="flex items-center justify-between bg-white rounded-lg p-4 shadow-sm border">
              <div className="flex items-center space-x-3">
                <span className="text-2xl">{selectedWidgetData.icon}</span>
                <div>
                  <h2 className="text-xl font-semibold text-gray-800">
                    {selectedWidgetData.title}
                  </h2>
                  <p className="text-gray-600 text-sm">
                    {selectedWidgetData.description}
                  </p>
                </div>
              </div>
              <button
                onClick={handleBackToGrid}
                className="px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors"
              >
                Back to Grid
              </button>
            </div>
            
            <div className="bg-white rounded-lg shadow-sm border" style={{ height: '600px' }}>
              <TradingViewWidget
                scriptSrc={selectedWidgetConfig.scriptSrc}
                config={selectedWidgetConfig.config}
                containerId={selectedWidget}
              />
            </div>
          </div>
        ) : (
          /* Widget Grid */
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {widgets.map((widget) => (
              <div
                key={widget.id}
                onClick={() => handleWidgetClick(widget.id)}
                className="bg-white rounded-lg shadow-sm border hover:shadow-lg hover:border-blue-200 transition-all duration-200 cursor-pointer group p-6"
              >
                <div className="flex flex-col items-center text-center space-y-3">
                  <div className="text-4xl group-hover:scale-110 transition-transform duration-200">
                    {widget.icon}
                  </div>
                  <h3 className="text-lg font-semibold text-gray-800 group-hover:text-blue-600 transition-colors">
                    {widget.title}
                  </h3>
                  <p className="text-gray-600 text-sm leading-relaxed">
                    {widget.description}
                  </p>
                  <div className="w-full pt-2 border-t border-gray-100 group-hover:border-blue-200 transition-colors">
                    <span className="text-blue-500 text-sm font-medium">
                      Click to view →
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default GlobalMarkets;