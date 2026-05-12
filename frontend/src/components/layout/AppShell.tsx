import { useState, useEffect } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { scanInfrastructure, getIdentity, type ScanResponse } from '../../api';
import { 
  CloudLightning, 
  Activity, 
  DollarSign, 
  Shield, 
  GitMerge, 
  CheckSquare, 
  ChevronLeft, 
  ChevronRight,
  User,
  AlertTriangle,
  Globe,
  Server
} from 'lucide-react';

export function AppShell() {
  const [collapsed, setCollapsed] = useState(false);
  const [data, setData] = useState<ScanResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [region, setRegion] = useState("ap-south-1");
  const [env, setEnv] = useState("production");

  const performScan = async (selectedRegion?: string, selectedEnv?: string) => {
    setLoading(true);
    try {
        const identity = await getIdentity();
        const accountId = identity.account_id;
        const currentRegion = selectedRegion || region;
        const currentEnv = selectedEnv || env;
        
        const responseData = await scanInfrastructure(accountId, currentRegion, [currentEnv]);
        setData(responseData);
    } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to connect to WINGS backend');
    } finally {
        setLoading(false);
    }
  };

  useEffect(() => {
    performScan();
  }, []);

  const navItems = [
    { to: '/dashboard/observability', icon: Activity, label: 'Observability' },
    { to: '/dashboard/cost', icon: DollarSign, label: 'Cost Intelligence' },
    { to: '/dashboard/security', icon: Shield, label: 'Security Governance' },
    { to: '/dashboard/rca', icon: GitMerge, label: 'Root Cause Analysis' },
    { to: '/dashboard/actions', icon: CheckSquare, label: 'Action Center' },
  ];

  return (
    <div className="min-h-screen bg-[#020617] text-slate-200 flex flex-col font-sans selection:bg-blue-500/30">
      
      {/* Top Navigation */}
      <header className="h-16 border-b border-slate-800/60 bg-[#020617]/80 backdrop-blur-xl flex items-center justify-between px-6 sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-700 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <CloudLightning className="w-5 h-5 text-white" />
          </div>
          <span className="text-xl font-black tracking-widest text-transparent bg-clip-text bg-gradient-to-r from-white to-slate-400">WINGS</span>
        </div>
        
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/20">
            <div className={`w-2 h-2 rounded-full ${loading ? 'bg-amber-500 animate-pulse' : error ? 'bg-red-500' : 'bg-emerald-500 animate-pulse'}`}></div>
            <span className={`text-xs font-bold tracking-wider uppercase ${loading ? 'text-amber-400' : error ? 'text-red-400' : 'text-emerald-400'}`}>
              {loading ? 'Scanning AWS...' : error ? 'Connection Error' : 'AWS Connected'}
            </span>
          </div>
          
          <div className="flex items-center gap-4 border-l border-slate-800 pl-6">
            <div className="text-right hidden md:block">
              <div className="text-sm font-semibold text-slate-200">Admin User</div>
              <div className="text-xs text-slate-500">Chief Cloud Officer</div>
            </div>
            <div className="w-10 h-10 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center cursor-pointer hover:bg-slate-700 transition-colors">
              <User className="w-5 h-5 text-slate-400" />
            </div>
          </div>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        <aside 
          className={`${collapsed ? 'w-20' : 'w-64'} transition-all duration-300 ease-in-out border-r border-slate-800/60 bg-[#060b19] flex flex-col`}
        >
          {!collapsed && (
            <div className="px-4 py-6 border-b border-slate-800 space-y-4">
              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-widest text-slate-500 font-bold px-1 flex items-center gap-2">
                  <Globe className="w-3 h-3" /> Target Region
                </label>
                <select 
                  value={region}
                  onChange={(e) => { setRegion(e.target.value); performScan(e.target.value, env); }}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg py-2 px-3 text-sm text-slate-300 focus:outline-none focus:border-blue-500 transition-colors"
                >
                  <option value="ap-south-1">ap-south-1 (Mumbai)</option>
                  <option value="us-east-1">us-east-1 (N. Virginia)</option>
                  <option value="us-west-2">us-west-2 (Oregon)</option>
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-widest text-slate-500 font-bold px-1 flex items-center gap-2">
                  <Server className="w-3 h-3" /> Environment
                </label>
                <select 
                  value={env}
                  onChange={(e) => { setEnv(e.target.value); performScan(region, e.target.value); }}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg py-2 px-3 text-sm text-slate-300 focus:outline-none focus:border-blue-500 transition-colors"
                >
                  <option value="production">Production</option>
                  <option value="staging">Staging</option>
                  <option value="development">Development</option>
                </select>
              </div>
            </div>
          )}
          
          <nav className="flex-1 py-6 flex flex-col gap-2 px-3">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => 
                  `flex items-center gap-3 px-3 py-3 rounded-xl transition-all duration-200 group ${
                    isActive 
                      ? 'bg-blue-500/10 text-blue-400 border border-blue-500/20 shadow-inner' 
                      : 'text-slate-400 hover:bg-slate-800/50 hover:text-slate-200 border border-transparent'
                  }`
                }
                title={collapsed ? item.label : undefined}
              >
                <item.icon className="w-5 h-5 shrink-0" />
                {!collapsed && <span className="font-medium whitespace-nowrap">{item.label}</span>}
              </NavLink>
            ))}
          </nav>
          
          <div className="p-4 border-t border-slate-800/60 space-y-2">
            <button 
              onClick={() => setCollapsed(!collapsed)}
              className="flex items-center justify-center w-full p-2 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-slate-800/50 transition-colors"
            >
              {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
            </button>
          </div>
        </aside>

        {/* Main Content Area */}
        <main className="flex-1 overflow-y-auto bg-gradient-to-br from-[#020617] to-[#0a0f1c] relative">
          <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-[0.02] pointer-events-none mix-blend-screen" />
          <div className="p-6 md:p-8 max-w-7xl mx-auto min-h-full">
            {loading ? (
              <div className="flex flex-col items-center justify-center h-[60vh] space-y-6">
                <div className="relative w-24 h-24">
                  <div className="absolute inset-0 border-4 border-slate-800 rounded-full"></div>
                  <div className="absolute inset-0 border-4 border-blue-500 rounded-full border-t-transparent animate-spin"></div>
                  <CloudLightning className="absolute inset-0 m-auto w-8 h-8 text-blue-400 animate-pulse" />
                </div>
                <div className="text-center space-y-2">
                  <div className="text-2xl font-bold text-white tracking-wide">
                    Scanning AWS Infrastructure
                  </div>
                  <div className="text-sm text-slate-500 font-mono">
                    Initializing LangGraph Multi-Agent Orchestration...
                  </div>
                </div>
              </div>
            ) : error ? (
              <div className="flex flex-col items-center justify-center h-[60vh] space-y-4">
                 <div className="w-20 h-20 bg-red-500/10 rounded-full flex items-center justify-center">
                   <AlertTriangle className="w-10 h-10 text-red-500" />
                 </div>
                 <h2 className="text-2xl font-bold text-white">Connection Failed</h2>
                 <p className="text-slate-400 max-w-md text-center">{error}</p>
                 <button onClick={() => window.location.reload()} className="mt-4 px-6 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-semibold transition-colors">
                   Retry Scan
                 </button>
              </div>
            ) : data ? (
              <Outlet context={{ data, refreshScan: performScan }} />
            ) : null}
          </div>
        </main>
      </div>
    </div>
  );
}
