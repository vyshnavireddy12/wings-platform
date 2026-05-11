import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { GitMerge, Clock, AlertCircle, PlayCircle, FileText, type LucideIcon } from 'lucide-react';
import { type ScanResponse, type IncidentReport } from '../../api';

export function RCATab() {
  const { data } = useOutletContext<{ data: ScanResponse }>();
  const [activePersona, setActivePersona] = useState<'engineer' | 'manager' | 'ceo'>('engineer');

  const findings: IncidentReport[] = data.vetted_outputs?.rca?.findings || [];
  const report = findings.length > 0 ? findings[0] : null;

  // Map causal chain to timeline events dynamically
  const timelineEvents = report && report.causal_chain ? report.causal_chain.map((chainEvent: string, index: number) => ({
    time: `T+${index}m`,
    title: `Event ${index + 1}`,
    desc: chainEvent,
    icon: AlertCircle,
    color: 'text-amber-400',
    bg: 'bg-amber-400/10'
  })) : [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Root Cause Analysis</h1>
          <p className="text-slate-400 mt-1">AI-generated postmortems and causal chains.</p>
        </div>
      </div>

      {!report ? (
        <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-12 text-center text-slate-500">
          <FileText className="w-16 h-16 text-slate-700 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-slate-300">No Incidents Detected</h2>
          <p className="mt-2">Your infrastructure is healthy. No root cause analysis required.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          
          {/* Causal Chain Timeline */}
          <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
            <div className="flex items-center gap-3 mb-8 pb-4 border-b border-slate-800">
              <Clock className="w-5 h-5 text-blue-400" />
              <h2 className="text-xl font-bold text-white">Incident Timeline</h2>
            </div>
            
            <div className="space-y-6 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-slate-700 before:to-transparent">
              {timelineEvents.map((event: { time: string, title: string, desc: string, icon: LucideIcon, color: string, bg: string }, idx: number) => (
                <div key={idx} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
                  <div className={`flex items-center justify-center w-10 h-10 rounded-full border-4 border-[#0f172a] ${event.bg} ${event.color} shadow shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 z-10`}>
                    <event.icon className="w-4 h-4" />
                  </div>
                  <div className="w-[calc(100%-4rem)] md:w-[calc(50%-2.5rem)] bg-slate-800/30 border border-slate-700/50 p-4 rounded-xl shadow-lg">
                    <div className="flex items-center justify-between mb-1">
                      <h3 className="font-bold text-slate-200">{event.title}</h3>
                      <time className="text-xs font-mono text-slate-500">{event.time}</time>
                    </div>
                    <p className="text-sm text-slate-400">{event.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Postmortem Modal */}
          <div className="bg-gradient-to-br from-[#0f172a]/80 to-[#1e1b4b]/50 backdrop-blur-xl border border-slate-700/50 rounded-2xl flex flex-col overflow-hidden shadow-2xl">
            <div className="p-6 border-b border-slate-800/60 bg-[#060b19]/40">
              <div className="flex items-center gap-3 mb-4">
                <FileText className="w-6 h-6 text-purple-400" />
                <h2 className="text-xl font-bold text-white">AI Incident Postmortem ({report.incident_id})</h2>
              </div>
              
              {/* Persona Tabs */}
              <div className="flex bg-slate-900/50 p-1 rounded-lg border border-slate-800 inline-flex">
                {(['engineer', 'manager', 'ceo'] as const).map((persona) => (
                  <button
                    key={persona}
                    onClick={() => setActivePersona(persona)}
                    className={`px-6 py-2 rounded-md text-sm font-semibold capitalize transition-all duration-200 ${
                      activePersona === persona 
                        ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/20' 
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                    }`}
                  >
                    {persona}
                  </button>
                ))}
              </div>
            </div>
            
            <div className="p-8 flex-1 overflow-y-auto">
              <div className="space-y-4 text-slate-300 leading-relaxed whitespace-pre-wrap">
                {report.audience_explanations[activePersona]}
              </div>
              {activePersona === 'engineer' && (
                <div className="mt-6 space-y-4">
                  <h4 className="text-blue-400 font-bold">Root Cause Summary</h4>
                  <p className="text-sm text-slate-300">{report.root_cause_summary}</p>
                  
                  <h4 className="text-emerald-400 font-bold">Immediate Fix Applied</h4>
                  <p className="text-sm text-slate-300">{report.immediate_fix}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
