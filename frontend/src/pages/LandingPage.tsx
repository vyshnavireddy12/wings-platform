import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CloudLightning, ArrowRight, Shield, Activity, DollarSign } from 'lucide-react';

export function LandingPage() {
  const [signInState, setSignInState] = useState<'initial' | 'connecting'>('initial');
  const navigate = useNavigate();

  const handleSignIn = () => {
    setSignInState('connecting');
  };

  const handleConnectAWS = () => {
    // Navigate to the main dashboard (defaults to observability)
    navigate('/dashboard/observability');
  };

  return (
    <div className="min-h-screen bg-[#020617] text-slate-200 selection:bg-accent/30 selection:text-white flex flex-col relative overflow-hidden">
      {/* Background decorations */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-7xl h-full pointer-events-none opacity-20">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-blue-600/30 blur-[120px]" />
        <div className="absolute top-[20%] right-[-10%] w-[30%] h-[50%] rounded-full bg-emerald-500/20 blur-[100px]" />
      </div>

      <nav className="border-b border-slate-800/60 bg-[#020617]/50 backdrop-blur-md p-6 flex items-center justify-between z-10">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-700 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <CloudLightning className="w-6 h-6 text-white" />
          </div>
          <span className="text-2xl font-black tracking-widest text-transparent bg-clip-text bg-gradient-to-r from-white to-slate-400">WINGS</span>
        </div>
        <div className="text-sm font-medium text-slate-400 hover:text-white transition-colors cursor-pointer">
          Documentation
        </div>
      </nav>

      <main className="flex-1 flex items-center justify-center p-6 z-10">
        <div className="max-w-4xl w-full mx-auto grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          
          {/* Left Column: Hero Copy */}
          <div className="space-y-8">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-400 text-sm font-semibold tracking-wide">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
              </span>
              WINGS Platform v2.0
            </div>
            
            <h1 className="text-5xl md:text-6xl font-black leading-[1.1] tracking-tight">
              <span className="block text-slate-300">Observe. Optimize. Analyze.</span>
              <span className="block text-transparent bg-clip-text bg-gradient-to-r from-blue-400 via-indigo-400 to-purple-400 mt-2">
                Your AI Chief Cloud Officer.
              </span>
            </h1>
            
            <p className="text-lg text-slate-400 max-w-xl leading-relaxed">
              Autonomous cloud governance powered by multi-agent reasoning. Secure your infrastructure, eliminate waste, and resolve incidents with zero human intervention.
            </p>

            <div className="flex gap-6 pt-4">
              <div className="flex items-center gap-2 text-sm font-medium text-slate-300">
                <Activity className="w-5 h-5 text-emerald-400" /> Real-time Observability
              </div>
              <div className="flex items-center gap-2 text-sm font-medium text-slate-300">
                <DollarSign className="w-5 h-5 text-emerald-400" /> Cost Intelligence
              </div>
              <div className="flex items-center gap-2 text-sm font-medium text-slate-300">
                <Shield className="w-5 h-5 text-emerald-400" /> Security Governance
              </div>
            </div>
          </div>

          {/* Right Column: Auth/Connect Card */}
          <div className="relative">
            <div className="absolute inset-0 bg-gradient-to-b from-blue-500/20 to-purple-600/20 rounded-2xl blur-xl" />
            <div className="relative bg-[#0f172a]/80 backdrop-blur-xl border border-slate-700/50 rounded-2xl p-8 shadow-2xl">
              
              {signInState === 'initial' ? (
                <div className="space-y-6">
                  <div className="text-center space-y-2">
                    <h2 className="text-2xl font-bold text-white">Welcome Back</h2>
                    <p className="text-sm text-slate-400">Sign in to access your command center</p>
                  </div>
                  
                  <div className="space-y-4">
                    <div className="space-y-2">
                      <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Email Address</label>
                      <input 
                        type="email" 
                        defaultValue="admin@wings-platform.com"
                        className="w-full bg-[#020617]/50 border border-slate-700 rounded-lg px-4 py-3 text-slate-200 focus:outline-none focus:border-blue-500 transition-colors"
                      />
                    </div>
                    <div className="space-y-2">
                      <label className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Password</label>
                      <input 
                        type="password" 
                        defaultValue="********"
                        className="w-full bg-[#020617]/50 border border-slate-700 rounded-lg px-4 py-3 text-slate-200 focus:outline-none focus:border-blue-500 transition-colors"
                      />
                    </div>
                  </div>

                  <button 
                    onClick={handleSignIn}
                    className="w-full bg-blue-600 hover:bg-blue-500 text-white font-semibold rounded-lg px-4 py-3 transition-all duration-200 flex items-center justify-center gap-2 shadow-lg shadow-blue-500/20"
                  >
                    Sign In <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              ) : (
                <div className="space-y-8 py-4">
                  <div className="text-center space-y-2">
                    <div className="w-16 h-16 bg-blue-500/10 border border-blue-500/30 rounded-2xl mx-auto flex items-center justify-center mb-6">
                      <CloudLightning className="w-8 h-8 text-blue-400" />
                    </div>
                    <h2 className="text-2xl font-bold text-white">Connect Your Cloud</h2>
                    <p className="text-sm text-slate-400 px-4">
                      WINGS needs permission to scan your AWS infrastructure and analyze logs.
                    </p>
                  </div>
                  
                  <div className="space-y-3">
                    <button 
                      onClick={handleConnectAWS}
                      className="w-full bg-slate-800 hover:bg-slate-700 border border-slate-600 text-white font-semibold rounded-lg px-4 py-4 transition-all duration-200 flex items-center justify-between group"
                    >
                      <div className="flex items-center gap-3">
                        <img src="https://upload.wikimedia.org/wikipedia/commons/9/93/Amazon_Web_Services_Logo.svg" alt="AWS" className="w-8 h-8 object-contain brightness-0 invert opacity-80 group-hover:opacity-100 transition-opacity" />
                        <span className="tracking-wide">Connect AWS Sandbox</span>
                      </div>
                      <ArrowRight className="w-5 h-5 text-slate-400 group-hover:text-white transition-colors" />
                    </button>
                    
                    <button disabled className="w-full bg-slate-800/50 border border-slate-700/50 text-slate-500 font-semibold rounded-lg px-4 py-3 flex items-center justify-between cursor-not-allowed">
                      <div className="flex items-center gap-3">
                        <span className="font-mono bg-slate-900 px-2 py-1 rounded text-xs border border-slate-700">GCP</span>
                        <span>Google Cloud (Coming Soon)</span>
                      </div>
                    </button>
                  </div>
                </div>
              )}

            </div>
          </div>

        </div>
      </main>
    </div>
  );
}
