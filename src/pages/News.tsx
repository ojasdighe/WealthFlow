import React, { useState, useEffect } from 'react';
import { Newspaper, TrendingUp, TrendingDown, ExternalLink, Filter, Search, Calendar, BarChart3, AlertCircle, RefreshCw, Globe } from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';

interface NewsItem {
  title: string;
  summary: string;
  link: string;
  source: string;
  published_date: string;
  sentiment_score: number;
  sentiment_label: string;
  themes: string[];
  market_impact: string;
  volatility_indicator: string;
  sector_impact: string[];
  indian_companies?: string[];
  currency_impact?: string;
  image_url?: string;
  author?: string;
}

interface MarketSummary {
  overall_sentiment: number;
  sentiment_label: string;
  positive_news: number;
  negative_news: number;
  neutral_news: number;
  top_themes: string[];
  market_mood: string;
  volatility_outlook: string;
  generated_at: string;
  error?: string;
}

interface SectorSentimentData {
  [sectorName: string]: {
    average_sentiment: number;
    sentiment_label: string;
    news_count: number;
    recent_news: number;
    investment_outlook: string;
  };
}

export default function News() {
  const [news, setNews] = useState<NewsItem[]>([]);
  const [marketSummary, setMarketSummary] = useState<MarketSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [sectorSentiment, setSectorSentiment] = useState<SectorSentimentData>({});
  const [refreshing, setRefreshing] = useState(false);
  const [dataSource, setDataSource] = useState<'backend' | 'newsapi' | 'rss' | 'mixed'>('backend');

  // API Configuration
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
  const NEWS_API_KEY = import.meta.env.VITE_NEWS_API_KEY;
  const NEWS_API_BASE_URL = 'https://newsapi.org/v2';
  const CORS_PROXY = 'https://api.allorigins.win/raw?url=';
  
  // Alternative CORS proxies as fallbacks
  const CORS_PROXIES = [
    'https://api.allorigins.win/raw?url=',
    'https://corsproxy.io/?',
    'https://cors-anywhere.herokuapp.com/'
  ];

  // Indian Finance RSS Feeds
  const INDIAN_RSS_FEEDS = [
    {
      name: 'Economic Times Markets',
      url: 'https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms',
      source: 'Economic Times'
    },
    {
      name: 'Business Standard Markets',
      url: 'https://www.business-standard.com/rss/markets-106.rss',
      source: 'Business Standard'
    },
    {
      name: 'Mint Markets',
      url: 'https://www.livemint.com/rss/markets',
      source: 'Mint'
    },
    {
      name: 'Financial Express Markets',
      url: 'https://www.financialexpress.com/market/rss/',
      source: 'Financial Express'
    },
    {
      name: 'Zee Business Markets',
      url: 'https://www.zeebiz.com/market-news.xml',
      source: 'Zee Business'
    }
  ];

  // News API search queries for Indian financial news
  const NEWS_API_QUERIES = [
    'India stock market BSE NSE Sensex Nifty',
    'RBI monetary policy repo rate India',
    'Indian banking sector HDFC SBI ICICI',
    'Indian IT sector TCS Infosys Wipro',
    'Reliance Industries earnings India',
    'FII investment India stock market'
  ];

  useEffect(() => {
    loadAllData();
  }, []);

  const loadAllData = async () => {
    setLoading(true);
    setError(null);
    
    try {
      // First try to load from backend API
      const backendSuccess = await loadFromBackend();
      
      if (!backendSuccess) {
        console.log('Backend failed, trying News API and RSS feeds...');
        await loadFromMultipleSources();
      } else {
        setDataSource('backend');
      }
    } catch (err) {
      console.error('Error loading data:', err);
      setError('Failed to load market data. Please check your connection.');
    } finally {
      setLoading(false);
    }
  };

  // Load from both News API and RSS feeds
  const loadFromMultipleSources = async () => {
    try {
      const allNews: NewsItem[] = [];
      let sourcesUsed: string[] = [];
      
      // Try News API first if key is available
      if (NEWS_API_KEY) {
        try {
          const newsApiData = await loadFromNewsAPI();
          allNews.push(...newsApiData);
          sourcesUsed.push('newsapi');
          console.log(`Loaded ${newsApiData.length} articles from News API`);
        } catch (newsApiError) {
          console.warn('News API failed:', newsApiError);
        }
      }
      
      // Try RSS feeds
      try {
        const rssNews = await loadFromRSSFeeds();
        allNews.push(...rssNews);
        sourcesUsed.push('rss');
        console.log(`Loaded ${rssNews.length} articles from RSS feeds`);
      } catch (rssError) {
        console.warn('RSS feeds failed:', rssError);
      }

      if (allNews.length === 0) {
        // If both fail, generate sample data
        console.log('All sources failed, generating sample data...');
        const sampleNews = generateSampleIndianNews();
        allNews.push(...sampleNews);
        setError('Using sample data - external news sources are currently unavailable. Please try refreshing later.');
        setDataSource('mixed');
      } else {
        // Set data source based on what worked
        if (sourcesUsed.includes('newsapi') && sourcesUsed.includes('rss')) {
          setDataSource('mixed');
        } else if (sourcesUsed.includes('newsapi')) {
          setDataSource('newsapi');
        } else {
          setDataSource('rss');
        }
      }

      // Process and set the news
      const uniqueNews = removeDuplicateNews(allNews);
      const sortedNews = uniqueNews
        .sort((a, b) => new Date(b.published_date).getTime() - new Date(a.published_date).getTime())
        .slice(0, 10); // Increased limit for more comprehensive coverage

      setNews(sortedNews);
      console.log(`Final news count: ${sortedNews.length}`);
      
    } catch (error) {
      console.error('Error in loadFromMultipleSources:', error);
      throw error;
    }
  };

  // Try to load from your FastAPI backend first
  const loadFromBackend = async (): Promise<boolean> => {
    try {
      console.log('Attempting to load from backend API...');
      
      const newsResponse = await fetch(`${API_BASE_URL}/indian-news/financial-news?limit=25`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (newsResponse.ok) {
        const newsData = await newsResponse.json();
        
        if (newsData.news && newsData.news.length > 0) {
          setNews(newsData.news);
          console.log(`Loaded ${newsData.news.length} articles from backend`);
          
          // Also try to get market summary
          try {
            const summaryResponse = await fetch(`${API_BASE_URL}/indian-news/market-summary`);
            if (summaryResponse.ok) {
              const summaryData = await summaryResponse.json();
              setMarketSummary(summaryData);
            }
          } catch (summaryErr) {
            console.warn('Failed to load market summary from backend:', summaryErr);
          }
          
          return true;
        }
      }
      
      throw new Error(`Backend API returned ${newsResponse.status}`);
    } catch (err) {
      console.warn('Backend API not available:', err);
      return false;
    }
  };

  // Load from News API
  const loadFromNewsAPI = async (): Promise<NewsItem[]> => {
    if (!NEWS_API_KEY) {
      console.warn('News API key not found in environment variables');
      return [];
    }

    try {
      const allNewsApiData: NewsItem[] = [];
      
      // Try multiple search queries for comprehensive coverage
      for (const query of NEWS_API_QUERIES) {
        try {
          const response = await fetch(
            `${NEWS_API_BASE_URL}/everything?` +
            `q=${encodeURIComponent(query)}&` +
            `language=en&` +
            `sortBy=publishedAt&` +
            `pageSize=10&` +
            `apiKey=${NEWS_API_KEY}`
          );

          if (!response.ok) {
            throw new Error(`News API returned ${response.status}`);
          }

          const data = await response.json();
          
          if (data.articles && data.articles.length > 0) {
            const processedArticles = data.articles
              .filter((article: any) => article.title && article.description)
              .filter((article: any) => isIndianFinanceRelevant(`${article.title} ${article.description}`.toLowerCase()))
              .map((article: any) => processNewsApiArticle(article));
            
            allNewsApiData.push(...processedArticles);
          }
        } catch (queryError) {
          console.warn(`News API query failed for "${query}":`, queryError);
        }
      }

      console.log(`News API returned ${allNewsApiData.length} relevant articles`);
      return allNewsApiData;

    } catch (error) {
      console.error('Error loading from News API:', error);
      return [];
    }
  };

  // Process News API article into our format
  const processNewsApiArticle = (article: any): NewsItem => {
    const content = `${article.title} ${article.description}`.toLowerCase();
    const sentiment = analyzeSentiment(content);
    const themes = extractThemes(content);
    const sectorImpact = extractSectorImpact(content);
    const companies = extractIndianCompanies(content);

    return {
      title: cleanText(article.title),
      summary: cleanText(article.description || ''),
      link: article.url || '#',
      source: article.source?.name || 'News API',
      published_date: article.publishedAt || new Date().toISOString(),
      sentiment_score: sentiment.score,
      sentiment_label: sentiment.label,
      themes,
      market_impact: assessMarketImpact(content, sentiment.score),
      volatility_indicator: assessVolatility(content),
      sector_impact: sectorImpact,
      indian_companies: companies,
      currency_impact: assessCurrencyImpact(content),
      image_url: article.urlToImage,
      author: article.author
    };
  };

  // Fallback to direct RSS parsing with CORS proxy
  const loadFromRSSFeeds = async (): Promise<NewsItem[]> => {
    try {
      const allNews: NewsItem[] = [];
      
      // Try to fetch from each RSS feed
      for (const feed of INDIAN_RSS_FEEDS) {
        try {
          const feedNews = await fetchRSSFeed(feed);
          if (feedNews.length > 0) {
            allNews.push(...feedNews);
            console.log(`Loaded ${feedNews.length} articles from ${feed.source}`);
          }
        } catch (feedError) {
          console.warn(`Failed to load from ${feed.source}:`, feedError);
        }
      }

      return allNews;
      
    } catch (error) {
      console.error('Error in loadFromRSSFeeds:', error);
      throw error;
    }
  };

  // Fetch individual RSS feed with multiple CORS proxy fallbacks
  const fetchRSSFeed = async (feed: { url: string; source: string; name: string }): Promise<NewsItem[]> => {
    const feedNews: NewsItem[] = [];
    
    // Try each CORS proxy
    for (const proxy of CORS_PROXIES) {
      try {
        const proxyUrl = `${proxy}${encodeURIComponent(feed.url)}`;
        console.log(`Trying to fetch ${feed.source} via ${proxy}`);
        
        const response = await fetch(proxyUrl, {
          method: 'GET',
          headers: {
            'Accept': 'application/xml, text/xml, */*',
          },
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }

        const xmlText = await response.text();
        console.log(`Received ${xmlText.length} characters from ${feed.source}`);
        
        if (xmlText.length < 100) {
          throw new Error('Response too short');
        }

        // Parse XML manually (simple approach)
        const parser = new DOMParser();
        const xmlDoc = parser.parseFromString(xmlText, 'text/xml');
        
        // Check for XML parsing errors
        const parseError = xmlDoc.getElementsByTagName('parsererror')[0];
        if (parseError) {
          throw new Error('XML parsing failed');
        }

        // Extract news items from XML
        const items = xmlDoc.querySelectorAll('item');
        console.log(`Found ${items.length} items in ${feed.source}`);
        
        items.forEach((item, index) => {
          try {
            if (index >= 8) return; // Limit per source
            
            const title = item.querySelector('title')?.textContent?.trim() || '';
            const description = item.querySelector('description')?.textContent?.trim() || '';
            const link = item.querySelector('link')?.textContent?.trim() || '#';
            const pubDate = item.querySelector('pubDate')?.textContent?.trim() || '';
            
            if (!title) return;
            
            // Clean HTML from description
            const cleanDescription = cleanHtmlText(description);
            
            // Analyze content
            const content = `${title} ${cleanDescription}`.toLowerCase();
            
            // Filter for Indian finance relevance
            if (!isIndianFinanceRelevant(content)) return;
            
            const sentiment = analyzeSentiment(content);
            const themes = extractThemes(content);
            const sectorImpact = extractSectorImpact(content);
            const companies = extractIndianCompanies(content);

            const newsItem: NewsItem = {
              title: cleanText(title),
              summary: cleanText(cleanDescription.substring(0, 300)) + (cleanDescription.length > 300 ? '...' : ''),
              link: link,
              source: feed.source,
              published_date: parsePubDate(pubDate) || new Date().toISOString(),
              sentiment_score: sentiment.score,
              sentiment_label: sentiment.label,
              themes,
              market_impact: assessMarketImpact(content, sentiment.score),
              volatility_indicator: assessVolatility(content),
              sector_impact: sectorImpact,
              indian_companies: companies,
              currency_impact: assessCurrencyImpact(content)
            };

            feedNews.push(newsItem);
          } catch (itemError) {
            console.warn(`Error processing item from ${feed.source}:`, itemError);
          }
        });

        console.log(`Successfully processed ${feedNews.length} articles from ${feed.source}`);
        return feedNews;

      } catch (proxyError) {
        console.warn(`Proxy ${proxy} failed for ${feed.source}:`, proxyError);
        continue;
      }
    }
    
    console.warn(`All proxies failed for ${feed.source}`);
    return [];
  };

  // Parse publication date
  const parsePubDate = (pubDate: string): string | null => {
    try {
      if (!pubDate) return null;
      
      // Try to parse various date formats
      const date = new Date(pubDate);
      if (isNaN(date.getTime())) {
        return null;
      }
      
      return date.toISOString();
    } catch {
      return null;
    }
  };

  // Check if content is relevant to Indian finance
  const isIndianFinanceRelevant = (content: string): boolean => {
    const indianKeywords = [
      'sensex', 'nifty', 'bse', 'nse', 'india', 'indian', 'mumbai', 'rbi',
      'rupee', 'sebi', 'dalal street', 'stock exchange', 'tcs', 'reliance',
      'hdfc', 'sbi', 'icici', 'infosys', 'lic', 'bajaj', 'adani', 'tata'
    ];
    
    const financeKeywords = [
      'stock', 'share', 'market', 'trading', 'invest', 'profit', 'loss',
      'earning', 'revenue', 'financial', 'economy', 'bank', 'fund', 'equity',
      'ipo', 'listing', 'quarter', 'growth', 'sector'
    ];
    
    const hasIndian = indianKeywords.some(keyword => content.includes(keyword));
    const hasFinance = financeKeywords.some(keyword => content.includes(keyword));
    
    return hasIndian && hasFinance;
  };

  // Generate sample Indian finance news for demonstration
  const generateSampleIndianNews = (): NewsItem[] => {
    return [
      {
        title: "Sensex rises 200 points on positive FII flows and IT sector gains",
        summary: "The benchmark Sensex closed 200 points higher today driven by strong performance in IT stocks and positive foreign institutional investor flows. Banking stocks also contributed to the rally.",
        link: "#",
        source: "Sample Data",
        published_date: new Date().toISOString(),
        sentiment_score: 0.4,
        sentiment_label: "Positive",
        themes: ["Index Movement", "IT Sector", "FII Activity"],
        market_impact: "Medium",
        volatility_indicator: "Low",
        sector_impact: ["IT", "Banking"],
        indian_companies: ["TCS", "Infosys", "HDFC Bank"],
        currency_impact: "Positive"
      },
      {
        title: "RBI maintains repo rate at 6.5%, focuses on inflation control",
        summary: "The Reserve Bank of India kept the repo rate unchanged at 6.5% in its latest monetary policy meeting. The central bank emphasized its commitment to keeping inflation within target range.",
        link: "#",
        source: "Sample Data", 
        published_date: new Date(Date.now() - 3600000).toISOString(),
        sentiment_score: 0.1,
        sentiment_label: "Neutral",
        themes: ["RBI Policy", "Monetary Policy"],
        market_impact: "High",
        volatility_indicator: "Moderate",
        sector_impact: ["Banking"],
        indian_companies: [],
        currency_impact: "Neutral"
      },
      {
        title: "Reliance Industries Q2 results beat estimates, stock surges 3%",
        summary: "Reliance Industries reported better-than-expected quarterly results with strong performance across petrochemicals and retail segments. The stock gained 3% in early trading.",
        link: "#",
        source: "Sample Data",
        published_date: new Date(Date.now() - 7200000).toISOString(),
        sentiment_score: 0.5,
        sentiment_label: "Very Positive",
        themes: ["Earnings", "Energy Sector"],
        market_impact: "High",
        volatility_indicator: "Low",
        sector_impact: ["Energy", "Retail"],
        indian_companies: ["Reliance Industries"],
        currency_impact: "Positive"
      }
    ];
  };

  // Clean HTML tags from text
  const cleanHtmlText = (html: string): string => {
    if (!html) return '';
    
    // Remove HTML tags
    const withoutTags = html.replace(/<[^>]*>/g, ' ');
    // Remove HTML entities
    const withoutEntities = withoutTags.replace(/&[^;]+;/g, ' ');
    // Clean up whitespace
    return withoutEntities.replace(/\s+/g, ' ').trim();
  };

  // Clean text function
  const cleanText = (text: string): string => {
    if (!text) return '';
    return text.replace(/\s+/g, ' ').trim();
  };

  // Simple sentiment analysis
  const analyzeSentiment = (text: string): { score: number; label: string } => {
    const positiveWords = ['gain', 'rise', 'up', 'surge', 'rally', 'bullish', 'positive', 'growth', 'strong', 'buy', 'optimistic', 'boost', 'record', 'high', 'profit', 'increase', 'beat', 'outperform'];
    const negativeWords = ['fall', 'drop', 'down', 'decline', 'crash', 'bearish', 'negative', 'weak', 'sell', 'pessimistic', 'loss', 'low', 'decrease', 'concern', 'worry', 'risk', 'miss', 'underperform'];
    
    let score = 0;
    const words = text.toLowerCase().split(/\s+/);
    
    words.forEach(word => {
      if (positiveWords.includes(word)) score += 1;
      if (negativeWords.includes(word)) score -= 1;
    });
    
    // Normalize score
    const normalizedScore = Math.max(-1, Math.min(1, score / Math.max(words.length / 10, 1)));
    
    let label = 'Neutral';
    if (normalizedScore > 0.3) label = 'Very Positive';
    else if (normalizedScore > 0.1) label = 'Positive';
    else if (normalizedScore < -0.3) label = 'Very Negative';
    else if (normalizedScore < -0.1) label = 'Negative';
    
    return { score: Number(normalizedScore.toFixed(3)), label };
  };

  // Extract themes from content
  const extractThemes = (content: string): string[] => {
    const themeKeywords = {
      'Index Movement': ['sensex', 'nifty', 'index', 'bse', 'nse'],
      'Banking Sector': ['bank', 'banking', 'sbi', 'hdfc', 'icici', 'axis'],
      'IT Sector': ['it', 'software', 'technology', 'tcs', 'infosys', 'wipro'],
      'RBI Policy': ['rbi', 'reserve bank', 'monetary policy', 'repo rate', 'interest rate'],
      'FII Activity': ['fii', 'foreign institutional', 'dii', 'institutional investor'],
      'Earnings': ['earnings', 'results', 'quarterly', 'profit', 'revenue'],
      'IPO News': ['ipo', 'initial public offering', 'listing'],
      'Currency': ['rupee', 'dollar', 'currency', 'exchange rate'],
      'Commodity': ['gold', 'silver', 'crude oil', 'commodity'],
      'Global Impact': ['global', 'international', 'us market', 'china', 'trade war']
    };
    
    const themes: string[] = [];
    
    Object.entries(themeKeywords).forEach(([theme, keywords]) => {
      if (keywords.some(keyword => content.includes(keyword))) {
        themes.push(theme);
      }
    });
    
    return themes.length > 0 ? themes : ['General Market'];
  };

  // Extract sector impact
  const extractSectorImpact = (content: string): string[] => {
    const sectors = {
      'Banking': ['bank', 'banking', 'sbi', 'hdfc', 'icici'],
      'IT': ['it', 'software', 'technology', 'tcs', 'infosys'],
      'Pharma': ['pharma', 'drug', 'medicine', 'healthcare'],
      'Auto': ['auto', 'automobile', 'car', 'maruti', 'tata motors'],
      'FMCG': ['fmcg', 'consumer goods', 'hindustan unilever'],
      'Energy': ['energy', 'power', 'oil', 'reliance', 'ongc'],
      'Telecom': ['telecom', 'airtel', 'jio', 'vodafone'],
      'Metals': ['metal', 'steel', 'tata steel', 'hindalco']
    };
    
    const impacts: string[] = [];
    
    Object.entries(sectors).forEach(([sector, keywords]) => {
      if (keywords.some(keyword => content.includes(keyword))) {
        impacts.push(sector);
      }
    });
    
    return impacts;
  };

  // Extract Indian companies mentioned
  const extractIndianCompanies = (content: string): string[] => {
    const companies = [
      'TCS', 'Reliance', 'HDFC Bank', 'Infosys', 'Hindustan Unilever', 'ICICI Bank',
      'SBI', 'Bharti Airtel', 'ITC', 'Kotak Mahindra Bank', 'Wipro', 'Asian Paints',
      'Maruti Suzuki', 'Bajaj Finance', 'Nestle India', 'HCL Technologies', 'Axis Bank',
      'Larsen & Toubro', 'Sun Pharma', 'Tata Motors', 'Tech Mahindra', 'IndusInd Bank',
      'Adani Group', 'Tata Group'
    ];
    
    return companies.filter(company => 
      content.includes(company.toLowerCase()) || 
      content.includes(company.replace(/\s+/g, '').toLowerCase())
    );
  };

  // Assess market impact
  const assessMarketImpact = (content: string, sentimentScore: number): string => {
    const highImpactWords = ['rbi', 'policy', 'budget', 'election', 'gdp', 'inflation', 'global', 'sensex', 'nifty'];
    const hasHighImpactWords = highImpactWords.some(word => content.includes(word));
    
    if (hasHighImpactWords || Math.abs(sentimentScore) > 0.4) return 'High';
    if (Math.abs(sentimentScore) > 0.2) return 'Medium';
    return 'Low';
  };

  // Assess volatility
  const assessVolatility = (content: string): string => {
    const volatilityWords = ['volatile', 'swing', 'fluctuation', 'uncertainty', 'risk'];
    const hasVolatilityWords = volatilityWords.some(word => content.includes(word));
    
    if (hasVolatilityWords) return 'High';
    if (content.includes('stable') || content.includes('steady')) return 'Low';
    return 'Moderate';
  };

  // Assess currency impact
  const assessCurrencyImpact = (content: string): string => {
    if (content.includes('rupee') || content.includes('dollar') || content.includes('currency')) {
      if (content.includes('strengthen') || content.includes('gain')) return 'Positive';
      if (content.includes('weaken') || content.includes('fall')) return 'Negative';
      return 'Mixed';
    }
    return 'Neutral';
  };

  // Remove duplicate news articles
  const removeDuplicateNews = (newsArray: NewsItem[]): NewsItem[] => {
    const seen = new Set();
    return newsArray.filter(item => {
      const identifier = item.title.substring(0, 50).toLowerCase();
      if (seen.has(identifier)) return false;
      seen.add(identifier);
      return true;
    });
  };

  // Generate market summary from real news data
  const generateMarketSummary = () => {
    if (news.length === 0) return;

    const sentimentScores = news.map(item => item.sentiment_score);
    const overallSentiment = sentimentScores.reduce((a, b) => a + b, 0) / sentimentScores.length;
    
    const positiveCount = sentimentScores.filter(score => score > 0.1).length;
    const negativeCount = sentimentScores.filter(score => score < -0.1).length;
    const neutralCount = news.length - positiveCount - negativeCount;

    // Extract top themes
    const allThemes: string[] = [];
    news.forEach(item => allThemes.push(...item.themes));
    const themeFrequency: { [key: string]: number } = {};
    allThemes.forEach(theme => themeFrequency[theme] = (themeFrequency[theme] || 0) + 1);
    
    const topThemes = Object.entries(themeFrequency)
      .sort(([,a], [,b]) => b - a)
      .slice(0, 5)
      .map(([theme]) => theme);

    // Determine market mood
    let marketMood = 'Mixed';
    if (overallSentiment > 0.2) marketMood = 'Optimistic';
    else if (overallSentiment < -0.2) marketMood = 'Cautious';

    // Determine volatility outlook
    const volatilityIndicators = news.map(item => item.volatility_indicator);
    const highVolCount = volatilityIndicators.filter(v => v === 'High').length;
    let volatilityOutlook = 'Moderate';
    if (highVolCount > news.length * 0.4) volatilityOutlook = 'High Volatility Expected';
    else if (highVolCount < news.length * 0.1) volatilityOutlook = 'Low Volatility Expected';

    const summary: MarketSummary = {
      overall_sentiment: Number(overallSentiment.toFixed(3)),
      sentiment_label: getSentimentLabel(overallSentiment),
      positive_news: positiveCount,
      negative_news: negativeCount,
      neutral_news: neutralCount,
      top_themes: topThemes,
      market_mood: marketMood,
      volatility_outlook: volatilityOutlook,
      generated_at: new Date().toISOString()
    };

    setMarketSummary(summary);
    generateSectorSentiment();
  };

  // Generate sector sentiment from real news
  const generateSectorSentiment = () => {
    const sectors = ['Banking', 'IT', 'Pharma', 'Auto', 'FMCG', 'Energy', 'Telecom', 'Metals'];
    const sectorData: SectorSentimentData = {};

    sectors.forEach(sector => {
      const sectorNews = news.filter(item => item.sector_impact.includes(sector));
      
      if (sectorNews.length > 0) {
        const avgSentiment = sectorNews.reduce((sum, item) => sum + item.sentiment_score, 0) / sectorNews.length;
        
        sectorData[sector] = {
          average_sentiment: Number(avgSentiment.toFixed(3)),
          sentiment_label: getSentimentLabel(avgSentiment),
          news_count: sectorNews.length,
          recent_news: sectorNews.filter(item => 
            new Date(item.published_date).getTime() > Date.now() - 24 * 60 * 60 * 1000
          ).length,
          investment_outlook: getInvestmentOutlook(avgSentiment)
        };
      }
    });

    setSectorSentiment(sectorData);
  };

  const getSentimentLabel = (score: number): string => {
    if (score > 0.3) return 'Very Positive';
    if (score > 0.1) return 'Positive';
    if (score > -0.1) return 'Neutral';
    if (score > -0.3) return 'Negative';
    return 'Very Negative';
  };

  const getInvestmentOutlook = (sentiment: number): string => {
    if (sentiment > 0.3) return 'Strong Buy';
    if (sentiment > 0.1) return 'Buy';
    if (sentiment > -0.1) return 'Hold';
    if (sentiment > -0.3) return 'Sell';
    return 'Strong Sell';
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    await loadAllData();
    setRefreshing(false);
  };

  // Update market summary when news changes
  useEffect(() => {
    if (news.length > 0) {
      generateMarketSummary();
    }
  }, [news]);

  const filteredNews = news.filter(item => {
    const categoryMatch = selectedCategory === 'all' || item.themes.some(theme => 
      theme.toLowerCase().includes(selectedCategory.toLowerCase())
    );
    const searchMatch = searchTerm === '' || 
      item.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.summary.toLowerCase().includes(searchTerm.toLowerCase());
    return categoryMatch && searchMatch;
  });

  const getSentimentIcon = (sentiment: string) => {
    switch (sentiment.toLowerCase()) {
      case 'positive':
      case 'very positive':
        return <TrendingUp className="h-4 w-4 text-green-500" />;
      case 'negative':
      case 'very negative':
        return <TrendingDown className="h-4 w-4 text-red-500" />;
      default:
        return <BarChart3 className="h-4 w-4 text-gray-500" />;
    }
  };

  const getSentimentColor = (sentiment: string) => {
    switch (sentiment.toLowerCase()) {
      case 'positive':
      case 'very positive':
        return 'bg-green-100 text-green-800 border-green-200';
      case 'negative':
      case 'very negative':
        return 'bg-red-100 text-red-800 border-red-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getMarketImpactColor = (impact: string) => {
    switch (impact?.toLowerCase()) {
      case 'high':
        return 'bg-red-100 text-red-800';
      case 'medium':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-green-100 text-green-800';
    }
  };

  const getDataSourceColor = () => {
    switch (dataSource) {
      case 'backend':
        return 'bg-green-100 text-green-800';
      case 'newsapi':
        return 'bg-blue-100 text-blue-800';
      case 'rss':
        return 'bg-purple-100 text-purple-800';
      case 'mixed':
        return 'bg-orange-100 text-orange-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getDataSourceText = () => {
    switch (dataSource) {
      case 'backend':
        return 'Backend API Connected';
      case 'newsapi':
        return 'News API Connected';
      case 'rss':
        return 'RSS Feeds (Direct)';
      case 'mixed':
        return 'Multiple Sources';
      default:
        return 'Unknown Source';
    }
  };

  // Prepare sentiment distribution data for chart
  const sentimentData = marketSummary ? [
    { name: 'Positive', value: marketSummary.positive_news, color: '#10b981' },
    { name: 'Negative', value: marketSummary.negative_news, color: '#ef4444' },
    { name: 'Neutral', value: marketSummary.neutral_news, color: '#6b7280' }
  ].filter(item => item.value > 0) : [];

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-600"></div>
        <div className="ml-4">
          <p className="text-lg font-medium text-gray-900">Loading Indian Market News...</p>
          <p className="text-sm text-gray-600">
            Fetching from multiple sources including News API...
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-full bg-gray-50">
      <div className="flex items-center justify-between p-6 bg-white border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Indian Financial News & Market Sentiment</h1>
          <p className="text-gray-600 mt-1">
            Real-time Indian market news with AI-powered sentiment analysis
          </p>
          <div className="flex items-center mt-2 text-sm space-x-3">
            <Globe className="h-4 w-4" />
            <span className={`px-2 py-1 rounded-full text-xs ${getDataSourceColor()}`}>
              {getDataSourceText()}
            </span>
            {NEWS_API_KEY && (
              <span className="text-xs text-green-600">✓ News API Configured</span>
            )}
            {!NEWS_API_KEY && (
              <span className="text-xs text-amber-600">⚠ News API Not Configured</span>
            )}
          </div>
          {error && (
            <div className="flex items-center mt-2 text-red-600">
              <AlertCircle className="h-4 w-4 mr-2" />
              <span className="text-sm">{error}</span>
            </div>
          )}
          {news.length === 0 && !loading && (
            <div className="flex items-center mt-2 text-amber-600">
              <AlertCircle className="h-4 w-4 mr-2" />
              <span className="text-sm">No news data available. Please check your connection and try refreshing.</span>
            </div>
          )}
        </div>
        
        <div className="flex items-center space-x-3">
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh News
          </button>
        </div>
      </div>

      <div className="p-6">
        {/* Market Summary Cards */}
        {marketSummary && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-6">
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <div className="flex items-center">
                <Newspaper className="h-8 w-8 text-blue-600" />
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Market Sentiment</p>
                  <p className="text-2xl font-bold text-gray-900">{marketSummary.sentiment_label}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <div className="flex items-center">
                <TrendingUp className="h-8 w-8 text-green-600" />
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Market Mood</p>
                  <p className="text-2xl font-bold text-gray-900">{marketSummary.market_mood}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <div className="flex items-center">
                <BarChart3 className="h-8 w-8 text-purple-600" />
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Volatility Outlook</p>
                  <p className="text-2xl font-bold text-gray-900">{marketSummary.volatility_outlook}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <div className="flex items-center">
                <Calendar className="h-8 w-8 text-orange-600" />
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">News Articles</p>
                  <p className="text-2xl font-bold text-gray-900">{news.length}</p>
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* News List */}
          <div className="lg:col-span-2 space-y-6">
            {/* Filters */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
              <div className="flex flex-col sm:flex-row items-start sm:items-center space-y-4 sm:space-y-0 sm:space-x-4">
                <div className="flex-1 relative w-full">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search Indian market news..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
                
                <div className="flex items-center space-x-2">
                  <Filter className="h-4 w-4 text-gray-400" />
                  <select
                    value={selectedCategory}
                    onChange={(e) => setSelectedCategory(e.target.value)}
                    className="border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="all">All Categories</option>
                    <option value="index">Index Movement</option>
                    <option value="banking">Banking</option>
                    <option value="it">IT Sector</option>
                    <option value="earnings">Earnings</option>
                    <option value="policy">RBI Policy</option>
                    <option value="fii">FII Activity</option>
                  </select>
                </div>
              </div>
            </div>

            {/* News Articles */}
            <div className="space-y-4">
              {filteredNews.length > 0 ? filteredNews.map((item, index) => (
                <div key={index} className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
                  {item.image_url && (
                    <div className="mb-4">
                      <img 
                        src={item.image_url} 
                        alt={item.title}
                        className="w-full h-48 object-cover rounded-lg"
                        onError={(e) => {
                          const target = e.target as HTMLImageElement;
                          target.style.display = 'none';
                        }}
                      />
                    </div>
                  )}
                  
                  <div className="flex items-start justify-between mb-3 flex-wrap gap-2">
                    <div className="flex items-center space-x-2 flex-wrap gap-2">
                      {getSentimentIcon(item.sentiment_label)}
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full border ${getSentimentColor(item.sentiment_label)}`}>
                        {item.sentiment_label}
                      </span>
                      <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getMarketImpactColor(item.market_impact)}`}>
                        {item.market_impact} Impact
                      </span>
                    </div>
                    
                    <div className="text-right text-sm">
                      <p className="text-gray-500">{item.source}</p>
                      <p className="text-xs text-gray-400">
                        {new Date(item.published_date).toLocaleDateString()}
                      </p>
                      {item.author && (
                        <p className="text-xs text-gray-400">By {item.author}</p>
                      )}
                    </div>
                  </div>
                  
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">
                    {item.title}
                  </h3>
                  
                  <p className="text-gray-700 mb-3">
                    {item.summary}
                  </p>
                  
                  {item.themes && item.themes.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-3">
                      {item.themes.slice(0, 3).map((theme, themeIndex) => (
                        <span key={themeIndex} className="inline-flex px-2 py-1 text-xs bg-blue-100 text-blue-800 rounded-full">
                          {theme}
                        </span>
                      ))}
                    </div>
                  )}
                  
                  {item.sector_impact && item.sector_impact.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-3">
                      <span className="text-xs text-gray-600">Sectors:</span>
                      {item.sector_impact.slice(0, 3).map((sector, sectorIndex) => (
                        <span key={sectorIndex} className="inline-flex px-2 py-1 text-xs bg-purple-100 text-purple-800 rounded-full">
                          {sector}
                        </span>
                      ))}
                    </div>
                  )}

                  {item.indian_companies && item.indian_companies.length > 0 && (
                    <div className="flex flex-wrap gap-2 mb-3">
                      <span className="text-xs text-gray-600">Companies:</span>
                      {item.indian_companies.slice(0, 3).map((company, companyIndex) => (
                        <span key={companyIndex} className="inline-flex px-2 py-1 text-xs bg-green-100 text-green-800 rounded-full">
                          {company}
                        </span>
                      ))}
                    </div>
                  )}
                  
                  <div className="flex items-center justify-between pt-3 border-t border-gray-200 flex-wrap gap-2">
                    <div className="flex items-center space-x-4 text-sm text-gray-500 flex-wrap gap-2">
                      <span>Sentiment: {item.sentiment_score?.toFixed(2) || 'N/A'}</span>
                      <span>Volatility: {item.volatility_indicator || 'N/A'}</span>
                      {item.currency_impact && (
                        <span>₹ Impact: {item.currency_impact}</span>
                      )}
                    </div>
                    
                    {item.link && item.link !== '#' && (
                      <a
                        href={item.link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center space-x-1 text-blue-600 hover:text-blue-700 text-sm font-medium"
                      >
                        <span>Read More</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </div>
                </div>
              )) : (
                <div className="text-center py-8">
                  <p className="text-gray-500">
                    {news.length === 0 ? 'No news articles available. Please try refreshing.' : 'No news articles match your search criteria.'}
                  </p>
                  <p className="text-sm text-gray-400 mt-2">
                    {news.length === 0 ? 'Check your internet connection and try again.' : 'Try adjusting your filters or search terms.'}
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {/* Sentiment Distribution */}
            {marketSummary && sentimentData.length > 0 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Sentiment Distribution</h3>
                
                <div className="h-48 mb-4">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={sentimentData}
                        cx="50%"
                        cy="50%"
                        innerRadius={40}
                        outerRadius={80}
                        paddingAngle={5}
                        dataKey="value"
                      >
                        {sentimentData.map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={entry.color} />
                        ))}
                      </Pie>
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                
                <div className="space-y-2">
                  {sentimentData.map((item) => (
                    <div key={item.name} className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <div 
                          className="w-3 h-3 rounded-full" 
                          style={{ backgroundColor: item.color }}
                        ></div>
                        <span className="text-sm text-gray-700">{item.name}</span>
                      </div>
                      <span className="text-sm font-medium text-gray-900">{item.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Top Themes */}
            {marketSummary && marketSummary.top_themes && marketSummary.top_themes.length > 0 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Trending Themes</h3>
                
                <div className="space-y-3">
                  {marketSummary.top_themes.slice(0, 5).map((theme, index) => (
                    <div key={index} className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                      <div className="flex-shrink-0">
                        <span className="inline-flex items-center justify-center w-6 h-6 bg-blue-100 text-blue-600 text-xs font-semibold rounded-full">
                          {index + 1}
                        </span>
                      </div>
                      <span className="text-sm font-medium text-gray-900">{theme}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Sector Sentiment */}
            {Object.keys(sectorSentiment).length > 0 && (
              <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Sector Sentiment</h3>
                
                <div className="space-y-3">
                  {Object.entries(sectorSentiment).slice(0, 6).map(([sector, data]) => (
                    <div key={sector} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="text-sm font-medium text-gray-900">{sector}</p>
                        <p className="text-xs text-gray-500">{data.news_count} articles</p>
                      </div>
                      <div className="text-right">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${getSentimentColor(data.sentiment_label)}`}>
                          {data.sentiment_label}
                        </span>
                        <p className="text-xs text-gray-500 mt-1">{data.average_sentiment?.toFixed(2) || 'N/A'}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Data Source Info */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Data Sources</h3>
              
              <div className="space-y-2">
                <div className="text-xs text-gray-600 mb-2">
                  Current Source: {getDataSourceText()}
                </div>
                
                {NEWS_API_KEY && (dataSource === 'newsapi' || dataSource === 'mixed') && (
                  <div className="text-xs text-green-600 mb-2">✓ News API Active</div>
                )}
                
                {(dataSource === 'rss' || dataSource === 'mixed') && (
                  <div>
                    <div className="text-xs text-gray-600 mb-1">RSS Feeds:</div>
                    {INDIAN_RSS_FEEDS.map((feed, index) => (
                      <div key={index} className="text-xs text-gray-500">• {feed.source}</div>
                    ))}
                  </div>
                )}
                
                <div className="text-xs text-gray-400 mt-3 p-3 bg-gray-50 rounded-lg">
                  {dataSource === 'backend' && 
                    'Connected to your FastAPI backend for optimized news processing and sentiment analysis.'
                  }
                  {dataSource === 'newsapi' && 
                    'Using News API for comprehensive Indian financial news coverage with high-quality articles.'
                  }
                  {dataSource === 'rss' && 
                    'Fetching directly from RSS feeds using CORS proxies. Some features may be limited.'
                  }
                  {dataSource === 'mixed' && 
                    'Using multiple sources (News API + RSS feeds) for comprehensive coverage of Indian financial markets.'
                  }
                </div>
              </div>
            </div>

            {/* Market Indicators */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Market Indicators</h3>
              
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Bull/Bear Ratio</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {marketSummary ? (marketSummary.positive_news / Math.max(marketSummary.negative_news, 1)).toFixed(1) : 'N/A'}
                  </span>
                </div>
                
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">News Volume</span>
                  <span className="text-sm font-semibold text-gray-900">{news.length} articles</span>
                </div>
                
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-600">Market Activity</span>
                  <span className="text-sm font-semibold text-green-600">
                    {news.length > 20 ? 'Very High' : news.length > 15 ? 'High' : news.length > 5 ? 'Medium' : 'Low'}
                  </span>
                </div>
                
                {marketSummary?.generated_at && (
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Last Updated</span>
                    <span className="text-xs text-gray-500">
                      {new Date(marketSummary.generated_at).toLocaleTimeString()}
                    </span>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}