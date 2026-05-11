import { useOutletContext } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceArea } from 'recharts';
import { Activity, Server, Database, Globe } from 'lucide-react';
import { type ScanResponse, type ObservabilityEvent } from '../../api';

export function ObservabilityTab() {
  const { data } = useOutletContext<{ data: ScanResponse }>();
  
  // Extract observability findings
  const findings: ObservabilityEvent[] = data.vetted_outputs?.observability?.findings || [];
  
  // Create dynamic time-series data based on real anomaly findings
  const generateChartData = () => {
    // If no anomaly, flat baseline
    const baseline = findings.length > 0 ? findings[0].baseline_value : 0;
    const peak = findings.length > 0 ? findings[0].current_value : 0;
    const isAnomaly = findings.length > 0;
    
    if (!isAnomaly) return [];

    return [
      { time: '00:00', cpu: baseline, memory: baseline + 5 },
      { time: '04:00', cpu: baseline, memory: baseline + 5 },
      { time: '08:00', cpu: baseline, memory: baseline + 5 },
      { time: '12:00', cpu: peak, memory: peak - 2 },
      { time: '16:00', cpu: peak - 5, memory: peak - 7 },
      { time: '20:00', cpu: baseline, memory: baseline + 5 },
      { time: '24:00', cpu: baseline, memory: baseline + 5 },
    ];
  };

  const chartData = generateChartData();
  const inventory = data.resource_inventory || [];
  const ec2Instances = inventory.filter(r => r.resource_type === 'EC2');
  const hasAnomaly = findings.length > 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Observability</h1>
          <p className="text-slate-400 mt-1">Real-time telemetry and anomaly detection across your fleet.</p>
        </div>
        <div className="flex gap-3">
          <select className="bg-slate-800 border border-slate-700 text-slate-300 rounded-lg px-4 py-2 focus:outline-none focus:border-blue-500">
            <option>Last 24 Hours</option>
            <option>Last 7 Days</option>
            <option>Last 14 Days</option>
          </select>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Active EC2 Instances', value: data.global_metrics?.ec2_count?.toString() || '0', icon: Server, color: 'text-blue-400', bg: 'bg-blue-500/10' },
          { label: 'RDS Clusters', value: data.global_metrics?.rds_count?.toString() || '0', icon: Database, color: 'text-purple-400', bg: 'bg-purple-500/10' },
          { label: 'Total Requests/sec', value: data.global_metrics?.requests_per_sec?.toString() || '0', icon: Globe, color: 'text-emerald-400', bg: 'bg-emerald-500/10' },
          { label: 'Active Anomalies', value: findings.length.toString(), icon: Activity, color: hasAnomaly ? 'text-red-400' : 'text-emerald-400', bg: hasAnomaly ? 'bg-red-500/10' : 'bg-emerald-500/10' },
        ].map((metric, i) => (
          <div key={i} className="bg-[#0f172a] border border-slate-800 rounded-2xl p-5 hover:border-slate-700 transition-colors">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-slate-400 text-sm font-medium">{metric.label}</p>
                <p className="text-3xl font-bold text-white mt-2">{metric.value}</p>
              </div>
              <div className={`w-10 h-10 rounded-xl ${metric.bg} flex items-center justify-center`}>
                <metric.icon className={`w-5 h-5 ${metric.color}`} />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Chart Area */}
        <div className="lg:col-span-2 bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h2 className="text-xl font-bold text-white">Compute Utilization (CPU & Memory)</h2>
              <p className="text-sm text-slate-400">Highlighted areas indicate AI-detected anomalous behavior.</p>
            </div>
            <div className="flex items-center gap-4 text-sm">
              <div className="flex items-center gap-2"><div className="w-3 h-3 rounded-full bg-blue-500"></div> CPU %</div>
              <div className="flex items-center gap-2"><div className="w-3 h-3 rounded-full bg-purple-500"></div> Memory %</div>
            </div>
          </div>

          <div className="h-[400px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                <XAxis dataKey="time" stroke="#64748b" tick={{fill: '#64748b'}} axisLine={false} tickLine={false} />
                <YAxis stroke="#64748b" tick={{fill: '#64748b'}} axisLine={false} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '8px' }}
                  itemStyle={{ color: '#e2e8f0' }}
                />
                
                {hasAnomaly && (
                  <ReferenceArea x1="08:00" x2="16:00" strokeOpacity={0} fill="#ef4444" fillOpacity={0.1} />
                )}

                <Line type="monotone" dataKey="cpu" stroke="#3b82f6" strokeWidth={3} dot={{r: 4, fill: '#3b82f6', strokeWidth: 0}} activeDot={{r: 6}} />
                <Line type="monotone" dataKey="memory" stroke="#a855f7" strokeWidth={3} dot={{r: 4, fill: '#a855f7', strokeWidth: 0}} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Inventory Sidebar */}
        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl overflow-hidden flex flex-col">
          <div className="p-6 border-b border-slate-800">
            <h2 className="text-lg font-bold text-white">Live Inventory</h2>
            <p className="text-xs text-slate-400 mt-1">Instances detected in {data.region}</p>
          </div>
          <div className="flex-1 overflow-y-auto max-h-[500px]">
            {ec2Instances.length === 0 ? (
              <div className="p-8 text-center text-slate-500 text-sm">No instances found.</div>
            ) : (
              <div className="divide-y divide-slate-800">
                {ec2Instances.map((inst, idx) => (
                  <div key={idx} className="p-4 hover:bg-slate-800/50 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-mono font-bold text-blue-400">{inst.resource_id}</p>
                        <p className="text-xs text-slate-500 mt-1">{inst.metadata.InstanceType} • {inst.state}</p>
                      </div>
                      <div className={`w-2 h-2 rounded-full ${inst.state === 'running' ? 'bg-emerald-500 animate-pulse' : 'bg-slate-600'}`} />
                    </div>
                    <a 
                      href={`https://${data.region}.console.aws.amazon.com/ec2-instance-connect/ssh?region=${data.region}&instanceId=${inst.resource_id}&osUser=ec2-user`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-3 w-full inline-flex items-center justify-center gap-2 bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold py-2 rounded-lg border border-slate-700 transition-colors"
                    >
                      Connect
                    </a>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
