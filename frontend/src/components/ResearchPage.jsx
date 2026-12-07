import React, { useState, useEffect, useRef } from 'react';
import { Search, Loader2, BookOpen, GitGraph, FileText, ChevronRight, MessageSquare, Terminal, X, ChevronDown, Layers, FlaskConical, Swords, Microscope, Rocket } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { motion, AnimatePresence } from 'framer-motion';
import { searchResearch } from '../api';

const MODES = [
    { id: 'executive', name: 'Executive Brief', icon: FileText, desc: '5 minute understanding' },
    { id: 'argument_map', name: 'Argument Map', icon: GitGraph, desc: 'See competing claims' },
    { id: 'research_tree', name: 'Research Tree', icon: BookOpen, desc: 'Explore the literature' },
];

const BRANCH_CONFIG = [
    { color: 'from-violet-500/20 to-violet-500/5', border: 'border-violet-500/30', accent: 'text-violet-400', dot: 'bg-violet-400', icon: Layers },
    { color: 'from-sky-500/20 to-sky-500/5', border: 'border-sky-500/30', accent: 'text-sky-400', dot: 'bg-sky-400', icon: FlaskConical },
    { color: 'from-amber-500/20 to-amber-500/5', border: 'border-amber-500/30', accent: 'text-amber-400', dot: 'bg-amber-400', icon: Swords },
    { color: 'from-rose-500/20 to-rose-500/5', border: 'border-rose-500/30', accent: 'text-rose-400', dot: 'bg-rose-400', icon: Microscope },
    { color: 'from-emerald-500/20 to-emerald-500/5', border: 'border-emerald-500/30', accent: 'text-emerald-400', dot: 'bg-emerald-400', icon: Rocket },
];

const ResearchTreeView = ({ data }) => {
    const [expanded, setExpanded] = useState({});
    const treeData = data?.json_structure || data;
    if (!treeData?.branches) return null;

    const toggleBranch = (id) => setExpanded(prev => ({ ...prev, [id]: !prev[id] }));
    const cap = (s) => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;

    return (
        <div className="space-y-4">
            {/* Core Question */}
            <div className="text-center mb-10">
                <div className="inline-block px-6 py-3 rounded-2xl bg-white/10 border border-white/20 backdrop-blur-sm">
                    <p className="text-white font-semibold text-lg tracking-wide">{treeData.core_question}</p>
                </div>
                {/* Connector line */}
                <div className="w-px h-8 bg-white/20 mx-auto mt-3" />
            </div>

            {/* Branches */}
            <div className="grid grid-cols-1 gap-4">
                {treeData.branches.map((branch, idx) => {
                    const cfg = BRANCH_CONFIG[idx % BRANCH_CONFIG.length];
                    const Icon = cfg.icon;
                    const isOpen = expanded[branch.id] !== false; // default open
                    return (
                        <motion.div
                            key={branch.id}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: idx * 0.08 }}
                            className={`rounded-xl border ${cfg.border} bg-gradient-to-br ${cfg.color} backdrop-blur-sm overflow-hidden`}
                        >
                            {/* Branch Header */}
                            <button
                                onClick={() => toggleBranch(branch.id)}
                                className="w-full flex items-center justify-between p-5 text-left group"
                            >
                                <div className="flex items-center gap-3">
                                    <div className={`p-2 rounded-lg bg-white/10 ${cfg.accent}`}>
                                        <Icon size={16} />
                                    </div>
                                    <div>
                                        <span className={`text-xs font-bold uppercase tracking-widest ${cfg.accent} opacity-70`}>Branch {branch.id}</span>
                                        <h3 className="text-white font-bold text-base mt-0.5">{branch.name}</h3>
                                    </div>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className={`text-xs ${cfg.accent} opacity-60`}>{branch.items?.length || 0} findings</span>
                                    <ChevronDown
                                        size={16}
                                        className={`${cfg.accent} transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}
                                    />
                                </div>
                            </button>

                            {/* Branch Items */}
                            <AnimatePresence>
                                {isOpen && (
                                    <motion.div
                                        initial={{ height: 0, opacity: 0 }}
                                        animate={{ height: 'auto', opacity: 1 }}
                                        exit={{ height: 0, opacity: 0 }}
                                        transition={{ duration: 0.2 }}
                                        className="overflow-hidden"
                                    >
                                        <div className="px-5 pb-5 space-y-3 border-t border-white/10 pt-4">
                                            {branch.items?.map((item, i) => (
                                                <motion.div
                                                    key={i}
                                                    initial={{ opacity: 0, x: -8 }}
                                                    animate={{ opacity: 1, x: 0 }}
                                                    transition={{ delay: i * 0.04 }}
                                                    className="flex items-start gap-3 group/item"
                                                >
                                                    <div className={`mt-2 w-2 h-2 rounded-full ${cfg.dot} flex-shrink-0 opacity-80 group-hover/item:opacity-100 transition-opacity`} />
                                                    <ReactMarkdown
                                                        components={{
                                                            p: ({ children }) => <p className="text-white/80 text-sm leading-relaxed group-hover/item:text-white/95 transition-colors m-0">{children}</p>,
                                                            strong: ({ children }) => <strong className="font-bold text-white">{children}</strong>,
                                                        }}
                                                    >
                                                        {cap(String(item))}
                                                    </ReactMarkdown>
                                                </motion.div>
                                            ))}
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </motion.div>
                    );
                })}
            </div>
        </div>
    );
};

const ResearchPage = () => {
    const [query, setQuery] = useState('');
    const [mode, setMode] = useState('executive');
    const [loading, setLoading] = useState(false);
    const [results, setResults] = useState({}); // { [modeId]: { papers: [], research: "" } }
    const [logs, setLogs] = useState([]);

    const logsEndRef = useRef(null);
    const logsContainerRef = useRef(null);
    const [showModePopup, setShowModePopup] = useState(false);

    const handleModeChange = (newMode) => {
        setMode(newMode);
        if (!currentResult) {
            setShowModePopup(true);
        }
    };

    useEffect(() => {
        if (logsEndRef.current) {
            const container = logsEndRef.current.parentElement;
            if (container) {
                container.scrollTo({ top: container.scrollHeight, behavior: 'instant' });
            }
        }
    }, [logs]);

    useEffect(() => {
        if (loading && logsContainerRef.current) {
            logsContainerRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }, [loading]);

    const handleSearch = async (e) => {
        e.preventDefault();
        if (!query.trim()) return;

        setLoading(true);
        // Clear only the current mode's result to trigger a refresh for this specific request
        setResults(prev => ({ ...prev, [mode]: null }));
        setLogs([]);

        const steps = [
            "Analyzing query intent...",
            "Connecting to OpenAlex knowledge graph...",
            `Searching for papers related to "${query}"...`,
            "Filtering results by citation impact...",
            "Reading abstracts...",
            "Synthesizing key insights...",
            `Generating ${MODES.find(m => m.id === mode).name}...`
        ];

        let stepIndex = 0;
        const logInterval = setInterval(() => {
            if (stepIndex < steps.length) {
                setLogs(prev => [...prev, { text: steps[stepIndex] }]);
                stepIndex++;
            } else {
                clearInterval(logInterval);
            }
        }, 800);

        try {
            const data = await searchResearch(query, mode);
            setResults(prev => ({ ...prev, [mode]: data }));
            setLogs(prev => [...prev, { text: "Synthesis complete.", success: true }]);
        } catch (err) {
            setLogs(prev => [...prev, { text: "Error: Failed to retrieve data.", error: true }]);
        } finally {
            setLoading(false);
            clearInterval(logInterval);
        }
    };

    const currentResult = results[mode];

    return (
        <div className="relative min-h-screen bg-black text-[#FFFFFF] flex flex-col font-ibm-plex-serif overflow-x-hidden" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
            {/* Background Image Overlay */}
            <div
                className="absolute inset-0 z-0 bg-cover bg-center opacity-[0.3] pointer-events-none"
                style={{ backgroundImage: "url('/research-page.png')" }}
            />
            {/* Header */}
            <header className="border-b border-[#FFFFFF]/10 p-4 flex items-center justify-between bg-black/60 backdrop-blur sticky top-0 z-50">
                <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#FFFFFF] to-[#c4bcae]" />
                    <h1 className="font-bold text-2xl tracking-tight text-[#FFFFFF] font-ibm-plex-serif" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
                        Parallax <span className="font-light">Research</span>
                    </h1>
                </div>

                <div className="flex bg-[#111] rounded-lg p-1 border border-[#FFFFFF]/10">
                    {MODES.map((m) => {
                        const Icon = m.icon;
                        return (
                            <button
                                key={m.id}
                                onClick={() => handleModeChange(m.id)}
                                className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm transition-all ${mode === m.id
                                    ? 'bg-[#FFFFFF] text-black shadow-sm font-bold'
                                    : 'text-[#FFFFFF]/60 hover:text-[#FFFFFF] hover:bg-[#FFFFFF]/5'
                                    }`}
                            >
                                <Icon size={14} />
                                {m.name}
                            </button>
                        )
                    })}
                </div>
            </header>

            {/* Main Content Area */}
            <main className="flex-1 flex overflow-hidden relative">

                {/* Left Column: Papers List */}
                {currentResult && (
                    <motion.div
                        initial={{ x: -20, opacity: 0 }}
                        animate={{ x: 0, opacity: 1 }}
                        className="flex-[0_0_380px] border-r border-[#FFFFFF]/10 flex flex-col bg-black/40 backdrop-blur-md overflow-hidden z-10"
                    >
                        <div className="p-6 border-b border-[#FFFFFF]/10 bg-black/80">
                            <h2 className="text-xs font-bold uppercase tracking-[0.3em] text-[#FFFFFF]/60">Sources Identified ({currentResult.papers?.length || 0})</h2>
                        </div>
                        <div className="flex-1 overflow-y-auto p-6 space-y-6 scrollbar-thin scrollbar-thumb-[#FFFFFF]/20 hover:scrollbar-thumb-[#FFFFFF]/40 transition-colors">
                            {currentResult.papers?.map((paper, idx) => (
                                <motion.div
                                    key={idx}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ delay: idx * 0.05 }}
                                    className="p-5 rounded-xl bg-[#FFFFFF]/5 border border-[#FFFFFF]/10 hover:border-[#FFFFFF]/30 transition-all group cursor-pointer shadow-lg backdrop-blur-sm"
                                >
                                    <h3 className="font-bold text-[#FFFFFF] mb-3 leading-tight text-base group-hover:text-white line-clamp-2">{paper.title}</h3>
                                    <div className="flex items-center gap-3 text-[10px] opacity-40 mb-4 font-mono tracking-widest">
                                        <span className="bg-[#FFFFFF]/10 px-2 py-0.5 rounded text-[#FFFFFF] font-bold">{paper.year || '2024'}</span>
                                        <span>•</span>
                                        <span>{paper.citation_count} CITATIONS</span>
                                    </div>
                                    <p className="text-xs text-[#FFFFFF]/60 line-clamp-3 leading-relaxed font-light">{paper.abstract || "No abstract available."}</p>
                                </motion.div>
                            ))}
                        </div>
                    </motion.div>
                )}

                {/* Center/Right: Synthesis & Search */}
                <div className="flex-1 flex flex-col relative overflow-hidden">

                    <div className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-[#FFFFFF]/20 p-8 md:p-12">

                        {/* Research Engine Hero & Input Module */}
                        <div className={`transition-all duration-700 ease-out ${!currentResult ? 'mt-[10vh] max-w-5xl mx-auto text-center px-4 mb-20' : 'mb-8'}`}>

                            {/* Professional Value Proposition */}
                            {!currentResult && (
                                <motion.div
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ duration: 1, ease: "easeOut" }}
                                    className="mb-16 space-y-6"
                                >
                                    <h1 className="text-4xl md:text-5xl font-semibold tracking-tight leading-tight font-ibm-plex-serif text-[#FFFFFF]" style={{ fontFamily: '"IBM Plex Serif", serif', textShadow: '0 0 10px rgba(255, 255, 255, 0.2)' }}>
                                        Turn research papers <br className="hidden md:block" /> into understanding.
                                    </h1>
                                    <p className="text-lg md:text-xl max-w-2xl mx-auto font-light leading-relaxed font-ibm-plex-serif text-[#FFFFFF]/90" style={{ fontFamily: '"IBM Plex Serif", serif', textShadow: '0 0 8px rgba(255, 255, 255, 0.1)' }}>
                                        Search across OpenAlex and Semantic Scholar. <br className="hidden md:block" />
                                        Summaries, disagreements, and evidence maps.
                                    </p>
                                </motion.div>
                            )}

                            {/* Professional Query Module */}
                            <form onSubmit={handleSearch} className={`relative group w-full ${!currentResult ? 'max-w-4xl' : 'max-w-3xl'} mx-auto ${loading ? 'opacity-80 pointer-events-none' : ''}`}>

                                <div className={`relative flex flex-col bg-black/60 border border-[#FFFFFF]/20 rounded-2xl p-6 transition-all duration-700 group-hover:border-[#FFFFFF]/50 focus-within:ring-[1.6px] ring-[#FFFFFF]/40 backdrop-blur-2xl shadow-[0_0_60px_rgba(255,255,255,0.1)] group-hover:shadow-[0_0_100px_rgba(255,255,255,0.3),_0_0_20px_rgba(255,255,255,0.2)] focus-within:shadow-[0_0_130px_rgba(255,255,255,0.4),_0_0_30px_rgba(255,255,255,0.3)] scrollbar-none`}>

                                    <div className="flex items-center gap-4 mb-4 border-b border-[#FFFFFF]/10 pb-4">
                                        <Terminal className="text-[#FFFFFF]/40 w-4 h-4" />
                                        <span className="text-[10px] uppercase tracking-widest opacity-40 font-ibm-plex-serif" style={{ fontFamily: '"IBM Plex Serif", serif' }}>Agentic Query Processor v1.0</span>
                                    </div>

                                    <textarea
                                        value={query}
                                        onChange={(e) => setQuery(e.target.value)}
                                        placeholder="Enter your research inquiry..."
                                        rows={!currentResult ? 3 : 1}
                                        className="w-full bg-transparent border-none outline-none text-2xl px-0 py-2 text-[#FFFFFF] placeholder-[#FFFFFF]/40 resize-none leading-snug font-ibm-plex-serif scrollbar-none overflow-hidden"
                                        style={{ fontFamily: '"IBM Plex Serif", serif' }}
                                        autoFocus
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter' && !e.shiftKey) {
                                                e.preventDefault();
                                                handleSearch(e);
                                            }
                                        }}
                                    />

                                    <div className="flex flex-wrap items-center justify-between mt-6 pt-6 border-t border-[#FFFFFF]/10 gap-6">
                                        {/* Integrated Mode Selection */}
                                        <div className="flex gap-2 p-1 bg-white/5 rounded-lg border border-white/10">
                                            {MODES.map((m) => (
                                                <button
                                                    key={m.id}
                                                    type="button"
                                                    onClick={() => handleModeChange(m.id)}
                                                    title={m.desc}
                                                    className={`px-3 py-1.5 rounded-md text-[10px] uppercase tracking-widest transition-all ${mode === m.id
                                                        ? 'bg-[#FFFFFF] text-black font-bold'
                                                        : 'text-[#FFFFFF]/40 hover:text-[#FFFFFF] hover:bg-white/5'
                                                        }`}
                                                >
                                                    {m.name}
                                                </button>
                                            ))}
                                        </div>

                                        <button
                                            type="submit"
                                            disabled={loading || !query.trim()}
                                            className="flex items-center gap-3 bg-[#FFFFFF]/90 text-black px-8 py-3 rounded-xl font-bold hover:bg-white disabled:opacity-30 disabled:cursor-not-allowed transition-all shadow-lg hover:shadow-[#FFFFFF]/20"
                                        >
                                            {loading ? <Loader2 className="animate-spin w-5 h-5" /> : (
                                                <>
                                                    <span className="text-xs tracking-widest uppercase font-bold">Execute Analysis</span>
                                                    <ChevronRight size={16} />
                                                </>
                                            )}
                                        </button>
                                    </div>
                                </div>
                            </form>

                            {/* Research Mode Selection Popup - Modal Overlay */}
                            <AnimatePresence>
                                {showModePopup && !currentResult && !loading && (
                                    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
                                        {/* Backdrop */}
                                        <motion.div
                                            initial={{ opacity: 0 }}
                                            animate={{ opacity: 1 }}
                                            exit={{ opacity: 0 }}
                                            onClick={() => setShowModePopup(false)}
                                            className="absolute inset-0 bg-black/80 backdrop-blur-sm"
                                        />

                                        {/* Modal Content */}
                                        <motion.div
                                            initial={{ opacity: 0, scale: 0.9, y: 30 }}
                                            animate={{ opacity: 1, scale: 1, y: 0 }}
                                            exit={{ opacity: 0, scale: 0.9, y: 30 }}
                                            transition={{ type: "spring", damping: 25, stiffness: 300 }}
                                            className="relative w-full max-w-lg bg-black/60 border border-[#FFFFFF]/40 rounded-3xl p-10 shadow-[0_0_100px_rgba(255,255,255,0.2)] backdrop-blur-3xl ring-1 ring-[#FFFFFF]/30 overflow-hidden"
                                        >
                                            {/* Card Gradient Overlay */}
                                            <div className="absolute inset-0 bg-gradient-to-br from-[#FFFFFF]/10 to-transparent pointer-events-none" />

                                            <button
                                                onClick={() => setShowModePopup(false)}
                                                className="absolute top-6 right-6 text-[#FFFFFF]/40 hover:text-white transition-colors"
                                            >
                                                <X size={24} />
                                            </button>

                                            <div className="flex flex-col items-center text-center">
                                                {MODES.filter(m => m.id === mode).map((m) => {
                                                    const Icon = m.icon;
                                                    return (
                                                        <React.Fragment key={m.id}>
                                                            <div className="p-5 rounded-2xl mb-6 bg-[#FFFFFF] text-black shadow-[0_0_30px_rgba(255,255,255,0.5)]">
                                                                <Icon size={40} />
                                                            </div>

                                                            <h3 className="text-3xl font-bold mb-4 font-ibm-plex-serif text-white">
                                                                {m.name}
                                                            </h3>

                                                            <p className="text-xl font-light leading-relaxed font-ibm-plex-serif text-[#FFFFFF]">
                                                                {m.desc}
                                                            </p>

                                                            <button
                                                                onClick={() => setShowModePopup(false)}
                                                                className="mt-10 bg-[#FFFFFF] text-black px-8 py-3 rounded-full font-bold uppercase tracking-widest text-xs hover:bg-white transition-all"
                                                            >
                                                                Got it
                                                            </button>
                                                        </React.Fragment>
                                                    )
                                                })}
                                            </div>
                                        </motion.div>
                                    </div>
                                )}
                            </AnimatePresence>

                            {/* Inline Logs Display (Below search bar when loading) */}
                            {(loading || (logs.length > 0 && !currentResult)) && (
                                <motion.div
                                    ref={logsContainerRef}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="max-w-xl mx-auto mt-8 text-left bg-black/60 backdrop-blur-md rounded-xl border border-[#FFFFFF]/10 p-6"
                                >
                                    <div className="flex items-center gap-2 text-[#FFFFFF] uppercase tracking-widest text-xs font-bold mb-4  font-ibm-plex-serif" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
                                        <Terminal size={14} /> Agent Runtime
                                    </div>
                                    <div className="space-y-3 text-sm h-[240px] overflow-y-auto scrollbar-none overscroll-contain font-ibm-plex-serif" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
                                        {logs.map((log, i) => (
                                            <motion.div
                                                key={i}
                                                initial={{ opacity: 0, x: -10 }}
                                                animate={{ opacity: 1, x: 0 }}
                                                className={`flex items-start gap-3 ${log.error ? 'text-red-400' : log.success ? 'text-green-400' : 'text-[#FFFFFF]/80'}`}
                                            >
                                                <span className="text-[#FFFFFF]/30">›</span>
                                                <span className=" font-ibm-plex-serif" style={{ fontFamily: '"IBM Plex Serif", serif' }}>{log.text}</span>
                                            </motion.div>
                                        ))}
                                        <div ref={logsEndRef} />
                                    </div>
                                </motion.div>
                            )}
                        </div>

                        {/* Analysis Output */}
                        <AnimatePresence>
                            {currentResult && !loading && (
                                <motion.div
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="max-w-5xl mx-auto bg-black/80 rounded-2xl border border-[#FFFFFF]/10 p-8 md:p-12 shadow-2xl backdrop-blur-md"
                                >
                                    <div className="prose prose-invert prose-lg max-w-none">
                                        {/* Row-wise Mode Header */}
                                        <div className="flex flex-col items-start gap-4 mb-10 pb-6 border-b border-[#FFFFFF]/10">
                                            <div className="bg-[#FFFFFF]/10 p-3 rounded-xl">
                                                {mode === 'executive' && <FileText size={28} className="text-[#FFFFFF]" />}
                                                {mode === 'argument_map' && <GitGraph size={28} className="text-[#FFFFFF]" />}
                                                {mode === 'research_tree' && <BookOpen size={28} className="text-[#FFFFFF]" />}
                                            </div>
                                            <div className="space-y-1">
                                                <h2 className="text-2xl font-bold m-0 text-[#FFFFFF] uppercase tracking-wider ">
                                                    {MODES.find(m => m.id === mode).name}
                                                </h2>
                                                <span className="text-sm text-[#FFFFFF]/40 uppercase tracking-widest block">Generative Synthesis Matrix</span>
                                            </div>
                                        </div>

                                        {/* Research Tree View */}
                                        {mode === 'research_tree' ? (
                                            <ResearchTreeView data={currentResult.research} />
                                        ) : typeof currentResult.research === 'string' ? (
                                            <ReactMarkdown
                                                components={{
                                                    h1: ({ node, ...props }) => (
                                                        <h1
                                                            style={{ fontSize: '2rem', fontWeight: 800, letterSpacing: '0.05em', marginTop: '2rem', marginBottom: '1rem', paddingBottom: '0.75rem', borderBottom: '1px solid rgba(255,255,255,0.12)', color: '#fff', textTransform: 'uppercase' }}
                                                            {...props}
                                                        />
                                                    ),
                                                    h2: ({ node, ...props }) => (
                                                        <h2
                                                            style={{ fontSize: '1.4rem', fontWeight: 700, marginTop: '2.5rem', marginBottom: '0.75rem', color: '#fff', paddingLeft: '0.75rem', borderLeft: '3px solid rgba(255,255,255,0.4)' }}
                                                            {...props}
                                                        />
                                                    ),
                                                    h3: ({ node, ...props }) => (
                                                        <h3
                                                            style={{ fontSize: '1.1rem', fontWeight: 700, marginTop: '1.75rem', marginBottom: '0.5rem', color: 'rgba(255,255,255,0.9)' }}
                                                            {...props}
                                                        />
                                                    ),
                                                    p: ({ node, ...props }) => (
                                                        <p
                                                            style={{ color: 'rgba(255,255,255,0.75)', lineHeight: 1.8, marginBottom: '1rem', fontSize: '0.97rem', fontWeight: 300 }}
                                                            {...props}
                                                        />
                                                    ),
                                                    ul: ({ node, ...props }) => (
                                                        <ul style={{ margin: '1rem 0 1.5rem 0', padding: 0, listStyle: 'none' }} {...props} />
                                                    ),
                                                    li: ({ node, children, ...props }) => (
                                                        <li style={{ display: 'flex', gap: '0.75rem', alignItems: 'flex-start', marginBottom: '0.6rem', color: 'rgba(255,255,255,0.78)', fontSize: '0.95rem', lineHeight: 1.7 }}>
                                                            <span style={{ marginTop: '0.55rem', width: '6px', height: '6px', borderRadius: '50%', background: 'rgba(255,255,255,0.4)', flexShrink: 0, display: 'inline-block' }} />
                                                            <span>{children}</span>
                                                        </li>
                                                    ),
                                                    hr: ({ node, ...props }) => (
                                                        <hr style={{ margin: '2rem 0', border: 'none', borderTop: '1px solid rgba(255,255,255,0.07)' }} {...props} />
                                                    ),
                                                    strong: ({ node, ...props }) => (
                                                        <strong style={{ fontWeight: 700, color: '#fff' }} {...props} />
                                                    ),
                                                    blockquote: ({ node, ...props }) => (
                                                        <blockquote style={{ borderLeft: '3px solid rgba(255,255,255,0.15)', paddingLeft: '1.25rem', margin: '1.5rem 0', color: 'rgba(255,255,255,0.5)', fontStyle: 'italic' }} {...props} />
                                                    ),
                                                    code: ({ node, inline, ...props }) => inline
                                                        ? <code style={{ background: 'rgba(255,255,255,0.08)', padding: '0.1em 0.4em', borderRadius: '4px', fontSize: '0.85em', color: 'rgba(255,255,255,0.85)' }} {...props} />
                                                        : <code style={{ display: 'block', background: 'rgba(255,255,255,0.05)', padding: '1rem', borderRadius: '8px', fontSize: '0.85em', color: 'rgba(255,255,255,0.8)', overflowX: 'auto' }} {...props} />,
                                                }}
                                            >
                                                {currentResult.research
                                                    // Strip duplicate title headings
                                                    .replace(/^#\s*Executive Brief\s*$/gim, '')
                                                    .replace(/^#\s*Argument Map\s*$/gim, '')
                                                    // Clean source citations into readable inline text
                                                    .replace(/\[Source:\s*["']?([^"'\]]+)["']?\]/gi, '*(Source: $1)*')
                                                    // Strip stray artifacts
                                                    .replace(/===.*?===/gs, '')
                                                    .replace(/Use standard Markdown format\.?/gi, '')
                                                    .replace(/<span[^>]*>.*?<\/span>/gi, '')
                                                    .trim()
                                                }
                                            </ReactMarkdown>
                                        ) : (
                                            <div className="bg-[#050505] p-4 rounded-lg overflow-x-auto border border-[#FFFFFF]/10 font-mono">
                                                <pre className="text-sm text-[#FFFFFF]/90">
                                                    {JSON.stringify(currentResult.research, null, 2)}
                                                </pre>
                                            </div>
                                        )}
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>
                    </div>

                </div>
            </main>
        </div>
    );
};

export default ResearchPage;
