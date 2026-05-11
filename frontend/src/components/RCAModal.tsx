import { useState } from 'react';
import type { IncidentReport } from '../api';

interface Props {
  report: IncidentReport;
  onClose: () => void;
}

export const RCAModal = ({ report, onClose }: Props) => {
  const [activeTab, setActiveTab] = useState<'engineer' | 'manager' | 'ceo'>('engineer');

  return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-4 z-50 backdrop-blur-sm">
      <div className="bg-dark border border-slate-800 rounded-xl w-full max-w-4xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        
        {/* Header */}
        <div className="p-6 border-b border-slate-800 flex justify-between items-center bg-darker">
          <div>
            <h2 className="text-2xl font-bold text-slate-100 flex items-center gap-3">
              <span className="text-danger animate-pulse">●</span> Root Cause Analysis
            </h2>
            <p className="text-slate-400 mt-1 text-sm font-mono">INCIDENT_ID: {report.incident_id}</p>
          </div>
          <button onClick={onClose} className="text-slate-500 hover:text-white transition-colors">
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-8">
          
          {/* Causal Chain */}
          <div>
            <h3 className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-4">Causal Chain (Mapped from Logs)</h3>
            <div className="space-y-3 relative before:absolute before:inset-0 before:ml-1 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-slate-700 before:to-transparent">
              {report.causal_chain.map((event, idx) => (
                <div key={idx} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
                  <div className="flex items-center justify-center w-3 h-3 rounded-full border border-darker bg-accent shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow" />
                  <div className="w-[calc(100%-2rem)] md:w-[calc(50%-2rem)] p-3 rounded border border-slate-800 bg-darker">
                    <p className="text-slate-300 font-mono text-xs">{event}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Audience Explanations */}
          <div>
            <div className="flex border-b border-slate-800 mb-6">
              {(['engineer', 'manager', 'ceo'] as const).map(tab => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`px-6 py-3 font-medium text-sm capitalize transition-colors ${
                    activeTab === tab 
                      ? 'text-accent border-b-2 border-accent bg-accent/5' 
                      : 'text-slate-500 hover:text-slate-300'
                  }`}
                >
                  {tab} View
                </button>
              ))}
            </div>

            <div className="bg-darker p-6 rounded-lg border border-slate-800 min-h-[150px]">
              <p className="text-slate-200 leading-relaxed">
                {report.audience_explanations[activeTab]}
              </p>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};
