import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { DollarSign, TrendingDown, HardDrive, Server } from 'lucide-react';
import { type ScanResponse, type CostOptimizationRecommendation } from '../../api';

const COLORS = ['#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#10b981', '#ec4899'];


export function CostIntelligenceTab() {
  const { data, refreshScan } = useOutletContext<{ data: ScanResponse, refreshScan: () => void }>();
  const [busyId, setBusyId] = useState<string | null>(null);

  // Extract cost findings
  const findings: CostOptimizationRecommendation[] = data.vetted_outputs?.cost?.findings || [];

  const handleQuickAction = async (finding: CostOptimizationRecommendation) => {
    // Find the corresponding ActionPayload in data.actions
    const actions = data.actions || [];
    console.log("Looking for action for resource:", finding.resource_id);
    console.log("Available actions:", actions);
    
    const action = actions.find(a => 
      a.resource_id === finding.resource_id && 
      (a.status === 'PENDING_HUMAN_APPROVAL' || a.status === 'PENDING')
    );
    
    if (!action) {
      const existingAction = actions.find(a => a.resource_id === finding.resource_id);
      if (existingAction) {
        alert(`Action for ${finding.resource_id} is in status: ${existingAction.status}. Quick actions only work for PENDING approval.`);
      } else {
        alert(`No remediation action generated for ${finding.resource_id}. Try refreshing the scan.`);
      }
      return;
    }

    setBusyId(finding.resource_id);
    try {
      const { approveAction } = await import('../../api');
      await approveAction(action.action_id, action.resource_id, action.action_type, true);
      refreshScan();
    } catch (error) {
      alert("Failed to execute quick action.");
    } finally {
      setBusyId(null);
    }
  };
  
  // Aggregate waste by resource type
  const wasteMap = findings.reduce((acc, finding) => {
    const type = finding.resource_type || 'Other';
    acc[type] = (acc[type] || 0) + finding.monthly_savings_usd;
    return acc;
  }, {} as Record<string, number>);
  
  const dynamicWasteData = Object.keys(wasteMap).map((type, index) => ({
    name: type,
    value: wasteMap[type],
    color: COLORS[index % COLORS.length]
  }));
  
  // If no findings, use an empty or default set to avoid rendering errors
  const wasteData = dynamicWasteData.length > 0 ? dynamicWasteData : [{ name: 'No Waste Detected', value: 1, color: '#10b981' }];

  const totalMonthlySavings = findings.reduce((sum, f) => sum + f.monthly_savings_usd, 0);
  const annualSavings = totalMonthlySavings * 12;
  
  // Show current findings and history
  const chartData = [
    ...(data.cost_history || []),
    { month: 'Current (Proj)', spend: totalMonthlySavings > 0 ? (data.cost_history?.length ? data.cost_history[data.cost_history.length-1].spend : 0) : 0, savings: totalMonthlySavings }
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Cost Intelligence</h1>
          <p className="text-slate-400 mt-1">Identify waste, enforce budgets, and track automated savings.</p>
        </div>
      </div>

      {/* Top Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-gradient-to-br from-[#0f172a] to-[#1e1b4b] border border-slate-800 rounded-2xl p-6 relative overflow-hidden">
          <div className="absolute top-0 right-0 p-4 opacity-10">
            <DollarSign className="w-24 h-24" />
          </div>
          <p className="text-slate-400 text-sm font-medium">Monthly Optimization Scope</p>
          <p className="text-4xl font-black text-white mt-2">${totalMonthlySavings.toLocaleString()}</p>
          <div className="mt-4 flex items-center gap-2 text-emerald-400 text-sm font-medium">
            <TrendingDown className="w-4 h-4" /> Potential Savings Found
          </div>
        </div>

        <div className="bg-gradient-to-br from-[#0f172a] to-[#064e3b] border border-slate-800 rounded-2xl p-6 relative overflow-hidden">
          <p className="text-slate-400 text-sm font-medium">Projected Annual Savings</p>
          <p className="text-4xl font-black text-emerald-400 mt-2">${annualSavings.toLocaleString()}</p>
          <p className="text-sm text-slate-400 mt-4">Based on {findings.length} active optimizations</p>
        </div>

        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
          <p className="text-slate-400 text-sm font-medium mb-4">Quick Actions</p>
          <div className="space-y-3">
            {findings.slice(0, 3).map((f, i) => (
              <button 
                key={i} 
                onClick={() => handleQuickAction(f)}
                disabled={busyId === f.resource_id}
                className="w-full bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-white text-sm font-medium rounded-lg py-2.5 px-3 transition-colors flex items-center gap-2 overflow-hidden border border-slate-700 hover:border-blue-500/50 group"
              >
                {busyId === f.resource_id ? (
                  <div className="w-4 h-4 border-2 border-blue-500 border-t-transparent rounded-full animate-spin shrink-0" />
                ) : (
                  f.resource_type === 'EC2' ? <Server className="w-4 h-4 text-amber-400 shrink-0" /> : <HardDrive className="w-4 h-4 text-red-400 shrink-0" />
                )} 
                <span className="truncate group-hover:text-blue-400 transition-colors">
                  {busyId === f.resource_id ? 'Executing...' : `${f.action_type}: ${f.resource_id}`}
                </span>
              </button>
            ))}
            {findings.length === 0 && (
              <div className="text-emerald-400 text-sm text-center py-2">Infrastructure fully optimized!</div>
            )}
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        
        {/* Waste Breakdown Pie Chart */}
        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
          <h2 className="text-lg font-bold text-white mb-6">Cloud Waste Breakdown</h2>
          <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={wasteData}
                  cx="50%"
                  cy="50%"
                  innerRadius={80}
                  outerRadius={110}
                  paddingAngle={5}
                  dataKey="value"
                  stroke="none"
                >
                  {wasteData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px', color: '#fff' }}
                  itemStyle={{ color: '#fff' }}
                  formatter={(value) => typeof value === 'number' && findings.length > 0 ? `$${value}` : ''}
                />
                <Legend 
                  verticalAlign="bottom" 
                  height={36} 
                  iconType="circle"
                  formatter={(value) => <span className="text-slate-300 ml-1">{value as string}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Spend vs Savings Bar Chart */}
        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
          <h2 className="text-lg font-bold text-white mb-6">Spend vs. Savings</h2>
          <div className="h-[300px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="month" stroke="#64748b" axisLine={false} tickLine={false} />
                <YAxis stroke="#64748b" axisLine={false} tickLine={false} tickFormatter={(val) => `$${val/1000}k`} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
                  cursor={{ fill: '#1e293b', opacity: 0.4 }}
                  formatter={(value) => `$${value}`}
                />
                <Legend iconType="circle" formatter={(value) => <span className="text-slate-300 ml-1 capitalize">{value as string}</span>} />
                <Bar dataKey="spend" stackId="a" fill="#3b82f6" radius={[0, 0, 4, 4]} />
                <Bar dataKey="savings" stackId="a" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

      </div>
    </div>
  );
}
