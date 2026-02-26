import React, { useState, useEffect } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line, Legend, BarChart as RechartsBarChart, Bar, ScatterChart, Scatter, ZAxis } from 'recharts';
import {
  Activity,
  TrendingUp,
  BarChart3,
  Monitor,
  Cpu,
  Globe,
  Bell,
  Settings,
  Search,
  Zap,
  Layers,
  BarChart,
  PieChart
} from 'lucide-react';

// Interfaces for our data
interface MetricsData {
  model: string;
  rmse: number;
  mae: number;
}

interface OptionData {
  K: number;
  ttm: number;
  mid: number;
  bs_price: number;
  merton_price: number;
  local_vol_price: number;
  iv: number;
}

interface ApiResponse {
  status: string;
  last_update: number;
  spot_price: number;
  metrics: MetricsData[];
  options: OptionData[];
  price_history: { time: string; price: number }[];
  insight: string;
}

const formatCurrency = (val: number) => `$${val.toFixed(2)}`;
const formatVol = (val: number) => `${(val * 100).toFixed(1)}%`;

function App() {
  const [data, setData] = useState<ApiResponse | null>(null);
  const [history, setHistory] = useState<{ time: string, bs_err: number, merton_err: number, lv_err: number }[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>('Analytics');
  const [symbol, setSymbol] = useState<string>('SPY');

  useEffect(() => {
    let tickCount = 0;
    setHistory([]); // Clear history chart when symbol changes

    const fetchData = async () => {
      try {
        const res = await fetch(`http://localhost:8000/api/metrics?symbol=${symbol}`);
        if (!res.ok) throw new Error('Network response was not ok');
        const json: ApiResponse = await res.json();

        // Add random jitter to simulate "live" ticks between major updates
        tickCount++;
        const jitter = Math.sin(tickCount) * 0.02;

        // Simulate live jitter on top of actual computed data
        const liveMetrics = json.metrics.map(m => ({
          ...m,
          rmse: m.rmse + (Math.random() * 0.05 * m.rmse),
          mae: m.mae + (Math.random() * 0.05 * m.mae)
        }));

        setData({ ...json, metrics: liveMetrics });

        const now = new Date();
        const timeStr = `${now.getHours()}:${now.getMinutes()}:${now.getSeconds()}`;

        const bsItem = liveMetrics.find(m => m.model === 'Black-Scholes');
        const mItem = liveMetrics.find(m => m.model === 'Merton Jump-Diffusion');
        const lItem = liveMetrics.find(m => m.model === 'Dupire Local Vol (proxy)');

        setHistory(prev => {
          const newHist = [...prev, {
            time: timeStr,
            bs_err: bsItem?.rmse || 0,
            merton_err: mItem?.rmse || 0,
            lv_err: lItem?.rmse || 0
          }];
          if (newHist.length > 20) newHist.shift(); // Keep last 20
          return newHist;
        });

        setError(null);
      } catch (err) {
        console.error("Failed to fetch data:", err);
        setError("API Disconnected. Please ensure `api.py` is running.");
      }
    };

    fetchData(); // Initial fetch
    const interval = setInterval(fetchData, 1000); // Poll every second for live feel
    return () => clearInterval(interval);
  }, [symbol]);

  return (
    <div className="flex h-screen overflow-hidden text-[#f0f0f5]">
      {/* Sidebar */}
      <div className="w-64 glass-panel border-r border-[#ffffff10] flex flex-col p-4 z-10">
        <div className="flex items-center gap-3 mb-10 px-2 mt-4">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#5e6ad2] to-[#00f2fe] flex items-center justify-center shadow-[0_0_15px_rgba(94,106,210,0.5)]">
            <Activity className="text-white w-6 h-6" />
          </div>
          <h1 className="text-xl font-bold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-400">
            QuantEngine
          </h1>
        </div>

        <nav className="flex-1 space-y-2">
          {[{ icon: BarChart3, label: 'Analytics' },
          { icon: Globe, label: 'Market Data' },
          { icon: Zap, label: 'Live Pricing' },
          { icon: Cpu, label: 'Model Metrics' }
          ].map((item, idx) => (
            <button
              key={idx}
              onClick={() => setActiveTab(item.label)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-300 ${activeTab === item.label ? 'bg-[#5e6ad2]/20 text-[#5e6ad2] border border-[#5e6ad2]/30 shadow-[0_0_15px_rgba(94,106,210,0.15)]' : 'text-gray-400 hover:text-white hover:bg-white/5'}`}
            >
              <item.icon className="w-5 h-5" />
              <span className="font-medium text-sm">{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="mt-auto pt-4 border-t border-[#ffffff10]">
          <button className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-gray-400 hover:text-white hover:bg-white/5 transition-colors">
            <Settings className="w-5 h-5" />
            <span className="font-medium text-sm">Settings</span>
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-y-auto">
        {/* Header */}
        <header className="h-20 glass-panel border-b border-[#ffffff10] flex items-center justify-between px-8 sticky top-0 z-20">
          <div className="flex items-center gap-4">
            <div className="live-indicator"></div>
            <span className="text-sm font-medium text-emerald-400 tracking-wide">SYSTEM ONLINE</span>
            {error && <span className="ml-4 text-sm text-red-400 flex items-center gap-2"><div className="w-2 h-2 rounded-full bg-red-500"></div>{error}</span>}
          </div>

          <div className="flex items-center gap-6">
            {/* Ticker Selector */}
            <div className="relative">
              <select
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
                className="bg-[#12121c]/80 border border-[#ffffff10] rounded-lg py-2 pl-4 pr-10 text-sm focus:outline-none focus:border-[#5e6ad2] focus:ring-1 focus:ring-[#5e6ad2] transition-all text-white appearance-none cursor-pointer font-bold"
              >
                <option value="SPY">SPY (S&P 500)</option>
                <option value="QQQ">QQQ (Nasdaq 100)</option>
                <option value="IWM">IWM (Russell 2000)</option>
                <option value="DIA">DIA (Dow Jones)</option>
                <option value="AAPL">AAPL (Apple Inc.)</option>
                <option value="NVDA">NVDA (Nvidia Corp)</option>
                <option value="MSFT">MSFT (Microsoft)</option>
                <option value="GOOGL">GOOGL (Alphabet)</option>
                <option value="AMZN">AMZN (Amazon.com)</option>
                <option value="TSLA">TSLA (Tesla Inc.)</option>
                <option value="META">META (Meta Platforms)</option>
              </select>
              <div className="absolute inset-y-0 right-0 flex items-center px-2 pointer-events-none text-gray-400">
                <svg className="w-4 h-4 fill-current" viewBox="0 0 20 20"><path fillRule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clipRule="evenodd"></path></svg>
              </div>
            </div>

            <div className="relative group">
              <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 group-hover:text-white transition-colors" />
              <input type="text" placeholder="Search parameters..." className="bg-[#12121c]/80 border border-[#ffffff10] rounded-full py-2 pl-10 pr-4 text-sm focus:outline-none focus:border-[#5e6ad2] focus:ring-1 focus:ring-[#5e6ad2] transition-all w-64 placeholder-gray-500 text-white" />
            </div>
            <button className="relative p-2 text-gray-400 hover:text-white transition-colors">
              <Bell className="w-5 h-5" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full border-2 border-[#12121c]"></span>
            </button>
            <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-purple-500 to-blue-500 p-[2px] cursor-pointer hover:shadow-[0_0_10px_rgba(139,92,246,0.5)] transition-all">
              <img src="https://i.pravatar.cc/100?img=33" alt="User" className="w-full h-full rounded-full border border-[#12121c]" />
            </div>
          </div>
        </header>

        {/* Dashboard Content */}
        <main className="flex-1 p-8 space-y-6 max-w-[1600px] mx-auto w-full">
          {activeTab === 'Analytics' ? (
            <>
              <div className="flex justify-between items-end mb-8">
                <div>
                  <h2 className="text-2xl font-bold mb-1">Pricing Model Calibration</h2>
                  <p className="text-gray-400 text-sm">Real-time RMSE metrics across financial models</p>
                </div>
                <div className="flex gap-2 text-sm text-gray-400">
                  Last Updated: <span className="text-white font-mono">{new Date().toLocaleTimeString()}</span>
                </div>
              </div>

              {/* KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {data?.metrics && data.metrics.length > 0 ? data.metrics.map((m, i) => (
                  <div key={i} className="glass-card p-6 flex flex-col justify-between h-40">
                    <div className="flex justify-between items-start">
                      <div className="text-sm font-medium text-gray-400 mb-2 truncate pr-2">{m.model}</div>
                      <div className={`p-2 rounded-lg bg-opacity-20 ${i === 0 ? 'bg-blue-500 text-blue-400' : i === 1 ? 'bg-purple-500 text-purple-400' : 'bg-emerald-500 text-emerald-400'}`}>
                        <Monitor className="w-4 h-4" />
                      </div>
                    </div>
                    <div>
                      <div className="text-3xl font-bold font-mono tracking-tight text-white mb-1">
                        {m.rmse.toFixed(4)}
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        <span className="text-gray-500">Root Mean Square Err</span>
                      </div>
                    </div>
                  </div>
                )) : [1, 2, 3].map(i => <div key={i} className="glass-card p-6 h-40 animate-pulse bg-gray-800/50"></div>)}
              </div>

              {/* Main Chart */}
              <div className="glass-card p-6 h-[400px]">
                <h3 className="text-sm font-medium text-gray-400 mb-6 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-[#5e6ad2]" />
                  Live Pricing Error (RMSE) Stream
                </h3>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={history} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" vertical={false} />
                    <XAxis dataKey="time" stroke="#6b7280" tick={{ fill: '#6b7280', fontSize: 12 }} dy={10} />
                    <YAxis stroke="#6b7280" tick={{ fill: '#6b7280', fontSize: 12 }} dx={-10} domain={['auto', 'auto']} />
                    <Tooltip
                      contentStyle={{ backgroundColor: 'rgba(18, 18, 28, 0.9)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px', boxShadow: '0 8px 32px rgba(0,0,0,0.5)' }}
                      itemStyle={{ fontSize: '13px', fontWeight: 500 }}
                      labelStyle={{ color: '#9ca3af', marginBottom: '8px', fontSize: '12px' }}
                    />
                    <Legend iconType="circle" wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                    <Line type="monotone" name="Black-Scholes" dataKey="bs_err" stroke="#3b82f6" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                    <Line type="monotone" name="Merton Jump" dataKey="merton_err" stroke="#a855f7" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                    <Line type="monotone" name="Local Vol" dataKey="lv_err" stroke="#10b981" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Options Table */}
              <div className="glass-card p-6 overflow-hidden">
                <div className="flex justify-between items-center mb-6">
                  <h3 className="text-sm font-medium text-gray-400">Priced Options (Median Maturity Snapshot)</h3>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left">
                    <thead className="text-xs text-gray-400 uppercase bg-[#ffffff05] rounded-lg">
                      <tr>
                        <th className="px-4 py-3 rounded-tl-lg">Strike (K)</th>
                        <th className="px-4 py-3">TTM (Years)</th>
                        <th className="px-4 py-3">Market Mid</th>
                        <th className="px-4 py-3">Merton Price</th>
                        <th className="px-4 py-3">Local Vol Price</th>
                        <th className="px-4 py-3 rounded-tr-lg text-right">Implied Vol</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data?.options && data.options.length > 0 ? data.options.slice(0, 8).map((opt, i) => (
                        <tr key={i} className="border-b border-[#ffffff05] hover:bg-[#ffffff05] transition-colors">
                          <td className="px-4 py-4 font-mono text-white">{formatCurrency(opt.K)}</td>
                          <td className="px-4 py-4 font-mono text-gray-400">{opt.ttm.toFixed(4)}</td>
                          <td className="px-4 py-4 font-mono text-emerald-400 font-medium">{formatCurrency(opt.mid)}</td>
                          <td className="px-4 py-4 font-mono text-gray-300">{formatCurrency(opt.merton_price)}</td>
                          <td className="px-4 py-4 font-mono text-gray-300">{formatCurrency(opt.local_vol_price)}</td>
                          <td className="px-4 py-4 font-mono text-purple-400 text-right">{formatVol(opt.iv)}</td>
                        </tr>
                      )) : [1, 2, 3, 4, 5].map(i => (
                        <tr key={i} className="border-b border-[#ffffff05]">
                          <td colSpan={6} className="px-4 py-4"><div className="h-4 bg-gray-800/50 rounded animate-pulse w-full"></div></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : activeTab === 'Market Data' ? (
            <div className="space-y-6">
              <div className="flex justify-between items-end mb-8">
                <div>
                  <h2 className="text-2xl font-bold mb-1">{symbol} Market Data Overview</h2>
                  <p className="text-gray-400 text-sm">Real-time underlying asset summary & dynamic insights</p>
                </div>
              </div>

              {/* TradingView Price Chart */}
              <div className="glass-card p-6 h-[400px] flex flex-col justify-center relative overflow-hidden">
                <div className="absolute top-6 left-6 z-10 flex flex-col pointer-events-none">
                  <span className="text-3xl font-mono text-white tracking-widest">{data?.spot_price ? formatCurrency(data.spot_price) : '---'}</span>
                  <span className="text-emerald-400 text-sm font-semibold flex items-center gap-1 mt-1">
                    <TrendingUp className="w-4 h-4" /> LIVE TICK
                  </span>
                </div>
                <div className="flex-1 w-full mt-4">
                  {data?.price_history ? (
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.price_history} margin={{ top: 20, right: 0, left: 0, bottom: 0 }}>
                        <defs>
                          <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                            <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4} />
                            <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                          </linearGradient>
                        </defs>
                        <CartesianGrid strokeDasharray="3 3" stroke="#ffffff08" vertical={false} />
                        <XAxis dataKey="time" stroke="#ffffff30" tick={{ fill: '#ffffff50', fontSize: 11 }} tickMargin={10} minTickGap={30} />
                        <YAxis domain={['auto', 'auto']} orientation="right" stroke="#ffffff30" tick={{ fill: '#ffffff50', fontSize: 11, fontFamily: 'monospace' }} tickFormatter={(val) => `$${val.toFixed(2)}`} />
                        <Tooltip
                          contentStyle={{ backgroundColor: '#12121c', borderColor: '#ffffff10', borderRadius: '8px' }}
                          itemStyle={{ color: '#fff', fontFamily: 'monospace' }}
                          labelStyle={{ color: '#888' }}
                          formatter={(value: any) => [`$${Number(value).toFixed(2)}`, 'Price']}
                        />
                        <Area type="monotone" dataKey="price" stroke="#3b82f6" strokeWidth={2} fillOpacity={1} fill="url(#colorPrice)" isAnimationActive={false} />
                      </AreaChart>
                    </ResponsiveContainer>
                  ) : (
                    <div className="h-full flex items-center justify-center"><p className="text-gray-500">Loading Price Feed...</p></div>
                  )}
                </div>
              </div>

              {/* AI Insights & Order Book */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="glass-card p-6 flex flex-col">
                  <div className="flex items-center gap-3 mb-4">
                    <Zap className="w-6 h-6 text-purple-400" />
                    <h3 className="text-lg font-medium text-white">Quantitative Insight Engine</h3>
                  </div>
                  <div className="flex-1 bg-[#ffffff05] rounded-lg p-6 flex items-center border-l-4 border-purple-500">
                    <p className="text-gray-300 text-lg leading-relaxed">{data?.insight || "Calculating real-time market dynamics..."}</p>
                  </div>
                </div>

                <div className="glass-card p-6 h-[250px] flex flex-col justify-center">
                  <h3 className="text-lg font-medium text-white mb-4">Order Book Depth</h3>
                  <div className="flex-1 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart
                        data={[
                          { price: (data?.spot_price || 100) * 0.95, bid: 1500, ask: 0 },
                          { price: (data?.spot_price || 100) * 0.98, bid: 3500, ask: 0 },
                          { price: (data?.spot_price || 100) * 0.99, bid: 5000, ask: 0 },
                          { price: (data?.spot_price || 100) * 1.00, bid: 1200, ask: 100 },
                          { price: (data?.spot_price || 100) * 1.01, bid: 0, ask: 4800 },
                          { price: (data?.spot_price || 100) * 1.02, bid: 0, ask: 3200 },
                          { price: (data?.spot_price || 100) * 1.05, bid: 0, ask: 1100 },
                        ]}
                        margin={{ top: 10, right: 30, left: 0, bottom: 0 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" vertical={false} />
                        <XAxis dataKey="price" stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} tickFormatter={(v) => `$${v.toFixed(0)}`} />
                        <YAxis stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} />
                        <Tooltip
                          contentStyle={{ backgroundColor: '#12121c', borderColor: '#ffffff10', borderRadius: '8px' }}
                          itemStyle={{ color: '#fff' }}
                        />
                        <Area type="step" dataKey="bid" stroke="#4ade80" fill="#4ade80" fillOpacity={0.3} />
                        <Area type="step" dataKey="ask" stroke="#f87171" fill="#f87171" fillOpacity={0.3} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </div>
          ) : activeTab === 'Live Pricing' ? (
            <div className="space-y-6">
              <div className="flex justify-between items-end mb-8">
                <div>
                  <h2 className="text-2xl font-bold mb-1">Live Pricing Feed</h2>
                  <p className="text-gray-400 text-sm">Streaming option quotes</p>
                </div>
              </div>

              <div className="glass-card p-6 overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs text-gray-400 uppercase bg-[#ffffff05] rounded-lg">
                    <tr>
                      <th className="px-4 py-3 rounded-tl-lg">Contract ID</th>
                      <th className="px-4 py-3">Type</th>
                      <th className="px-4 py-3">Strike</th>
                      <th className="px-4 py-3">Bid</th>
                      <th className="px-4 py-3">Ask</th>
                      <th className="px-4 py-3 rounded-tr-lg text-right">Volume</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data?.options ? data.options.map((opt, i) => {
                      // Generate a fake bid/ask spread around the mid
                      const spread = opt.mid * 0.02;
                      const bid = opt.mid - spread / 2;
                      const ask = opt.mid + spread / 2;
                      return (
                        <tr key={i} className="border-b border-[#ffffff05] hover:bg-[#ffffff05] transition-colors">
                          <td className="px-4 py-4 font-mono text-gray-300">SPY231215C00{opt.K}000</td>
                          <td className="px-4 py-4"><span className="px-2 py-1 rounded bg-blue-500/20 text-blue-400 text-xs text-bold">CALL</span></td>
                          <td className="px-4 py-4 font-mono text-white">{formatCurrency(opt.K)}</td>
                          <td className="px-4 py-4 font-mono text-red-400">{formatCurrency(bid)}</td>
                          <td className="px-4 py-4 font-mono text-emerald-400">{formatCurrency(ask)}</td>
                          <td className="px-4 py-4 font-mono text-gray-400 text-right">{Math.floor(Math.random() * 5000)}</td>
                        </tr>
                      )
                    }) : null}
                  </tbody>
                </table>
              </div>
            </div>
          ) : activeTab === 'Model Metrics' ? (
            <div className="space-y-6">
              <div className="flex justify-between items-end mb-8">
                <div>
                  <h2 className="text-2xl font-bold mb-1">Quantitative Model Diagnostics</h2>
                  <p className="text-gray-400 text-sm">Deep dive into error analysis and calibration stats</p>
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="glass-card p-6 h-[350px] flex flex-col items-center justify-center">
                  <h3 className="text-lg font-medium text-white mb-2 self-start w-full">Implied Volatility Smile</h3>
                  <div className="flex-1 w-full">
                    {data?.options ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={data.options} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" vertical={false} />
                          <XAxis dataKey="K" type="number" domain={['dataMin', 'dataMax']} stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} tickFormatter={(val) => `$${val}`} />
                          <YAxis stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} tickFormatter={(val) => `${(val * 100).toFixed(0)}%`} domain={['auto', 'auto']} />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#12121c', borderColor: '#ffffff10', borderRadius: '8px' }}
                            itemStyle={{ color: '#fff' }}
                            formatter={(value: any) => [`${(Number(value) * 100).toFixed(2)}%`, 'IV']}
                            labelFormatter={(label) => `Strike: $${label}`}
                          />
                          <Line type="monotone" dataKey="iv" stroke="#a855f7" strokeWidth={3} dot={{ r: 4, fill: '#a855f7', strokeWidth: 0 }} activeDot={{ r: 6 }} />
                        </LineChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="h-full flex items-center justify-center"><p className="text-gray-500">Loading Vol Surface...</p></div>
                    )}
                  </div>
                </div>
                <div className="glass-card p-6 h-[350px] flex flex-col items-center justify-center">
                  <h3 className="text-lg font-medium text-white mb-2 self-start w-full">Model Error Distribution</h3>
                  <div className="flex-1 w-full">
                    {data?.metrics ? (
                      <ResponsiveContainer width="100%" height="100%">
                        <RechartsBarChart data={data.metrics} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" vertical={false} />
                          <XAxis dataKey="model" stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} />
                          <YAxis stroke="#ffffff50" tick={{ fill: '#ffffff50', fontSize: 12 }} />
                          <Tooltip
                            contentStyle={{ backgroundColor: '#12121c', borderColor: '#ffffff10', borderRadius: '8px' }}
                            itemStyle={{ color: '#fff' }}
                            cursor={{ fill: '#ffffff05' }}
                          />
                          <Legend wrapperStyle={{ paddingTop: '10px' }} />
                          <Bar dataKey="rmse" name="RMSE" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="mae" name="MAE" fill="#ef4444" radius={[4, 4, 0, 0]} />
                        </RechartsBarChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="h-full flex items-center justify-center"><p className="text-gray-500">Calculating Errors...</p></div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-[600px] flex items-center justify-center glass-card">
              <div className="text-center">
                <Globe className="w-16 h-16 text-[#5e6ad2]/50 mx-auto mb-4" />
                <h2 className="text-2xl font-bold text-white mb-2">{activeTab}</h2>
                <p className="text-gray-400">This module is currently initializing stream processing...</p>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
