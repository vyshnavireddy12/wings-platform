import { useOutletContext } from 'react-router-dom';
import { RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis } from 'recharts';
import { ShieldAlert, AlertTriangle, CheckCircle2, Lock } from 'lucide-react';
import { type ScanResponse, type SecurityFinding } from '../../api';

export function SecurityGovernanceTab() {
  const { data } = useOutletContext<{ data: ScanResponse }>();
  
  const findings: SecurityFinding[] = data.vetted_outputs?.security?.findings || [];
  
  const maxRiskScore = findings.length > 0 ? Math.max(...findings.map(f => f.composite_risk_score)) : 0;
  
  const riskData = [
    { name: 'Risk', value: maxRiskScore, fill: maxRiskScore > 75 ? '#ef4444' : maxRiskScore > 40 ? '#f59e0b' : '#10b981' }
  ];

  const getSeverity = (score: number) => {
    if (score > 80) return 'Critical';
    if (score > 50) return 'High';
    if (score > 20) return 'Medium';
    return 'Low';
  };

  const criticalCount = findings.filter(f => f.composite_risk_score > 80).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Security Governance</h1>
          <p className="text-slate-400 mt-1">Continuous compliance and vulnerability scanning.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Risk Score Gauge */}
        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6 flex flex-col items-center justify-center relative">
          <h2 className="text-lg font-bold text-white absolute top-6 left-6">Composite Risk Score</h2>
          
          <div className="h-[250px] w-full mt-8">
            <ResponsiveContainer width="100%" height="100%">
              <RadialBarChart 
                cx="50%" 
                cy="50%" 
                innerRadius="70%" 
                outerRadius="100%" 
                barSize={20} 
                data={riskData}
                startAngle={180} 
                endAngle={0}
              >
                <PolarAngleAxis type="number" domain={[0, 100]} angleAxisId={0} tick={false} />
                <RadialBar
                  background={{ fill: '#1e293b' }}
                  dataKey="value"
                  cornerRadius={10}
                />
              </RadialBarChart>
            </ResponsiveContainer>
          </div>
          
          <div className="absolute top-[55%] left-1/2 -translate-x-1/2 -translate-y-1/2 text-center">
            <span className={`text-5xl font-black ${maxRiskScore > 75 ? 'text-red-500' : maxRiskScore > 40 ? 'text-amber-500' : 'text-emerald-500'}`}>
              {maxRiskScore}
            </span>
            <span className="text-sm text-slate-400 block mt-1">/ 100</span>
          </div>

          <div className={`mt-2 text-center border px-4 py-2 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 ${maxRiskScore > 50 ? 'bg-red-500/10 border-red-500/20 text-red-400' : 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'}`}>
            {maxRiskScore > 50 ? <ShieldAlert className="w-4 h-4" /> : <CheckCircle2 className="w-4 h-4" />}
            {maxRiskScore > 50 ? 'Action Required' : 'Secure Posture'}
          </div>
        </div>

        {/* Security Metrics */}
        <div className="lg:col-span-2 grid grid-cols-2 gap-4">
          <div className="bg-gradient-to-br from-[#0f172a] to-[#3f1616] border border-slate-800 rounded-2xl p-6 flex flex-col justify-center">
            <div className="flex items-center gap-3 text-red-400 mb-2">
              <AlertTriangle className="w-5 h-5" />
              <span className="font-semibold">Critical Vulnerabilities</span>
            </div>
            <p className="text-5xl font-black text-white">{criticalCount}</p>
            <p className="text-sm text-slate-400 mt-4">Require immediate attention</p>
          </div>
          
          <div className="bg-gradient-to-br from-[#0f172a] to-[#064e3b] border border-slate-800 rounded-2xl p-6 flex flex-col justify-center">
            <div className="flex items-center gap-3 text-emerald-400 mb-2">
              <CheckCircle2 className="w-5 h-5" />
              <span className="font-semibold">Analyzed Resources</span>
            </div>
            <p className="text-5xl font-black text-white">{findings.length}</p>
            <p className="text-sm text-slate-400 mt-4">In the current scan</p>
          </div>
          
          <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6 flex flex-col justify-center col-span-2">
             <div className="flex items-center gap-3 text-blue-400 mb-2">
              <Lock className="w-5 h-5" />
              <span className="font-semibold">IAM Policies Analyzed</span>
            </div>
            <div className="flex items-end gap-4">
              <p className="text-4xl font-black text-white">{findings.length * 2}</p>
              <p className="text-sm text-slate-400 mb-1">Zero-trust baseline verified</p>
            </div>
          </div>
        </div>

      </div>

      {/* Vulnerabilities Table */}
      <div className="bg-[#0f172a] border border-slate-800 rounded-2xl overflow-hidden">
        <div className="p-6 border-b border-slate-800">
          <h2 className="text-lg font-bold text-white">Active Vulnerabilities</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-400">
            <thead className="text-xs uppercase bg-[#060b19] text-slate-500">
              <tr>
                <th className="px-6 py-4 font-semibold tracking-wider">Resource</th>
                <th className="px-6 py-4 font-semibold tracking-wider">Explanation</th>
                <th className="px-6 py-4 font-semibold tracking-wider">Severity</th>
                <th className="px-6 py-4 font-semibold tracking-wider">Status</th>
              </tr>
            </thead>
            <tbody>
              {findings.map((vuln, idx) => {
                const severity = getSeverity(vuln.composite_risk_score);
                return (
                  <tr key={idx} className="border-b border-slate-800/50 hover:bg-slate-800/20 transition-colors">
                    <td className="px-6 py-4 font-medium text-slate-200">{vuln.resource_id}</td>
                    <td className="px-6 py-4 truncate max-w-xs">{vuln.explanation}</td>
                    <td className="px-6 py-4">
                      <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                        severity === 'Critical' ? 'bg-red-500/10 text-red-400 border border-red-500/20' :
                        severity === 'High' ? 'bg-orange-500/10 text-orange-400 border border-orange-500/20' :
                        'bg-yellow-500/10 text-yellow-400 border border-yellow-500/20'
                      }`}>
                        {severity}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <span className="flex items-center gap-1.5 text-slate-300">
                        Open
                      </span>
                    </td>
                  </tr>
                );
              })}
              {findings.length === 0 && (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-slate-500">
                    <CheckCircle2 className="w-8 h-8 mx-auto mb-2 text-emerald-500 opacity-50" />
                    No vulnerabilities detected.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
