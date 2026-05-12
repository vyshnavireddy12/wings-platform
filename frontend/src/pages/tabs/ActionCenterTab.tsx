import { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import { CheckCircle2, RotateCcw, AlertTriangle, X, Check, Loader2 } from 'lucide-react';
import { type ScanResponse, type ActionPayload, approveAction, rollbackAction } from '../../api';

export function ActionCenterTab() {
  const { data, refreshScan } = useOutletContext<{ data: ScanResponse, refreshScan: () => void }>();
  
  // Initialize state with real actions from backend
  const [actions, setActions] = useState<ActionPayload[]>(data.actions || []);
  const [processingId, setProcessingId] = useState<string | null>(null);

  useEffect(() => {
    // Sync state if new data arrives
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setActions(data.actions || []);
  }, [data.actions]);

  const formatTime = () => "10:00"; // Default window

  const handleAction = async (action: ActionPayload, approved: boolean) => {
    setProcessingId(action.action_id);
    try {
      // Call the live backend API
      await approveAction(action.action_id, action.resource_id, action.action_type, approved);
      
      // Instantly update the local state to reflect the decision
      setActions(prev => prev.map(a => 
        a.action_id === action.action_id 
          ? { ...a, status: approved ? 'EXECUTED' : 'REJECTED' } 
          : a
      ));

      // If approved and executed, trigger a refresh to show AWS state change
      if (approved) {
        setTimeout(() => refreshScan(), 1000); 
      }
    } catch (error) {
      console.error("Failed to approve action:", error);
      alert("Failed to communicate with WINGS backend. Please try again.");
    } finally {
      setProcessingId(null);
    }
  };

  const handleRollback = async (action: ActionPayload) => {
    setProcessingId(action.action_id);
    try {
      await rollbackAction(action.action_id, action.resource_id, action.action_type);
      setActions(prev => prev.map(a => 
        a.action_id === action.action_id ? { ...a, status: 'ROLLBACK' } : a
      ));
    } catch (error) {
      alert("Failed to trigger rollback.");
    } finally {
      setProcessingId(null);
    }
  };

  // Filter actions by tiers
  const tier3Actions = actions.filter(a => a.tier === 3 && a.status === 'PENDING_HUMAN_APPROVAL');
  const tier2Actions = actions.filter(a => a.tier === 2 && a.status === 'EXECUTED');
  const tier1Actions = actions.filter(a => a.tier === 1 && a.status === 'EXECUTED');

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-white tracking-tight">Action Center</h1>
        <p className="text-slate-400 mt-1">Review, approve, or rollback AI-generated infrastructure changes.</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Tier 3: Human Approval */}
        <div className="lg:col-span-2 space-y-4">
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-500" />
            Tier 3: Pending Approvals
            <span className="ml-2 bg-amber-500 text-black text-xs font-bold px-2 py-0.5 rounded-full">{tier3Actions.length}</span>
          </h2>
          
          {tier3Actions.length === 0 ? (
            <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-8 text-center text-slate-500">
              <CheckCircle2 className="w-12 h-12 text-slate-700 mx-auto mb-3" />
              <p>All clear! No pending approvals.</p>
            </div>
          ) : (
            tier3Actions.map(action => (
              <div key={action.action_id} className="bg-gradient-to-r from-amber-500/10 to-[#0f172a] border border-amber-500/30 rounded-2xl p-6 shadow-lg shadow-amber-900/10">
                <div className="flex flex-col md:flex-row md:items-start justify-between gap-6">
                  <div className="space-y-2">
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-mono bg-amber-500/20 text-amber-400 px-2 py-1 rounded border border-amber-500/30">{action.action_id}</span>
                      <h3 className="text-lg font-bold text-white">{action.action_type}</h3>
                    </div>
                    <p className="text-slate-300 leading-relaxed text-sm">{action.reasoning}</p>
                    <div className="flex items-center gap-4 text-xs font-medium text-slate-400 pt-2">
                      <span>Resource: {action.resource_id}</span>
                      <span>•</span>
                      <span className="text-blue-400">Confidence: {action.confidence_score}%</span>
                    </div>
                    <div className="bg-[#060b19] p-3 rounded-lg border border-slate-800 font-mono text-xs text-slate-400 mt-2 break-all">
                      &gt; {action.command}
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-3 shrink-0">
                    <button 
                      onClick={() => handleAction(action, false)}
                      disabled={processingId === action.action_id}
                      className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-white font-semibold transition-colors border border-slate-700 flex items-center gap-2"
                    >
                      {processingId === action.action_id ? <Loader2 className="w-4 h-4 animate-spin" /> : <X className="w-4 h-4" />} Reject
                    </button>
                    <button 
                      onClick={() => handleAction(action, true)}
                      disabled={processingId === action.action_id}
                      className="px-6 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 text-black font-bold transition-colors shadow-lg shadow-amber-500/20 flex items-center gap-2"
                    >
                      {processingId === action.action_id ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />} Approve
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Sidebar: Tier 1 & 2 */}
        <div className="space-y-8">
          
          {/* Tier 2: Rollback Window */}
          <div className="bg-[#0f172a] border border-blue-500/30 rounded-2xl p-6 shadow-lg shadow-blue-900/10 relative overflow-hidden">
            <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/10 rounded-full blur-2xl -mr-10 -mt-10 pointer-events-none" />
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <RotateCcw className="w-5 h-5 text-blue-400" />
              Active Rollback Window
            </h2>
            
            {tier2Actions.length === 0 ? (
              <div className="text-center text-slate-500 text-sm py-4">No active Tier 2 actions.</div>
            ) : (
              <div className="space-y-4">
                {tier2Actions.map(action => (
                  <div key={action.action_id} className="bg-[#060b19] border border-slate-800 rounded-xl p-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-semibold text-slate-300">{action.action_type}</span>
                      <span className="text-blue-400 font-mono font-bold tracking-wider">{formatTime()}</span>
                    </div>
                    <p className="text-xs text-slate-500 mb-4 truncate">{action.resource_id}</p>
                    <button 
                      onClick={() => handleRollback(action)}
                      disabled={processingId === action.action_id}
                      className="w-full py-2 bg-slate-800 hover:bg-slate-700 text-blue-400 text-sm font-semibold rounded-lg border border-slate-700 transition-colors flex items-center justify-center gap-2"
                    >
                      {processingId === action.action_id ? <Loader2 className="w-4 h-4 animate-spin" /> : <RotateCcw className="w-4 h-4" />} Trigger Rollback
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Tier 1: Auto Executed */}
          <div className="bg-[#0f172a] border border-slate-800 rounded-2xl p-6">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
              Recent Auto-Executions
            </h2>
            <div className="space-y-4">
              {tier1Actions.length === 0 ? (
                <div className="text-center text-slate-500 text-sm py-2">No recent Tier 1 actions.</div>
              ) : (
                tier1Actions.map((action, i) => (
                  <div key={i} className="flex gap-4">
                    <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-2 shrink-0 shadow-[0_0_8px_rgba(16,185,129,0.8)]" />
                    <div className="overflow-hidden">
                      <h4 className="text-sm font-bold text-slate-200 truncate">{action.action_type}</h4>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-slate-400 truncate">{action.resource_id}</span>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

        </div>

      </div>
    </div>
  );
}
