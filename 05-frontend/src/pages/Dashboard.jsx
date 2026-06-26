// src/pages/Dashboard.jsx

import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { InvestigationService } from '../services/api';
import Timeline from '../components/Timeline';
import NetworkGraph from '../components/NetworkGraph';
import { Activity, Search, AlertCircle, Loader2 } from 'lucide-react';

/**
 * Dashboard principal de l'OSINT Nexus - Ba7ath
 * Centralise la cartographie relationnelle et la chronologie de procédure.
 */
const Dashboard = () => {
    // États de l'application
    const [caseId, setCaseId] = useState('ICSID ARB/23/18');
    const [timelineData, setTimelineData] = useState({ nodes: [] });
    const [graphData, setGraphData] = useState({ nodes: [], links: [] });
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    // Debug brut de la réponse timeline
    const [timelineRaw, setTimelineRaw] = useState(null);

    // Filtre de timeline (all | criminal | funding | transparency | doc)
    const [activeFilter, setActiveFilter] = useState('all');

    /**
     * Récupère et nettoie les données (Graphe + Timeline)
     */
    const fetchData = useCallback(async () => {
        if (!caseId.trim()) return;

        setLoading(true);
        setError(null);

        try {
            const API_BASE = 'http://127.0.0.1:8000/api/v1';
            const encodedId = encodeURIComponent(caseId);

            console.log('=== FETCH DATA ===');
            console.log('Case ID:', caseId);

            // Appels parallèles pour la performance
            const [timelineRes, graphRes] = await Promise.all([
                // endpoint master timeline : /timeline/{case_id}/master
                InvestigationService.getTimeline(caseId),
                axios.get(`${API_BASE}/graph/case/${encodedId}`),
            ]);

            console.log('Timeline raw response from service:', timelineRes);
            console.log('Graph raw response:', graphRes?.data);
            setTimelineRaw(timelineRes);

            // --- 1. NETTOYAGE RADICAL DU GRAPHE (SÉCURITÉ ANTI-CRASH) ---
            const rawNodes = graphRes.data?.nodes || [];
            const rawLinks = graphRes.data?.links || [];

            const cleanNodes = rawNodes
                .filter((n) => n && n.id)
                .map((n) => ({ ...n })); // clone pour casser les refs D3

            const validNodeIds = new Set(cleanNodes.map((n) => n.id));

            const safeLinks = rawLinks
                .filter((l) => l && l.source && l.target)
                .filter(
                    (l) => validNodeIds.has(l.source) && validNodeIds.has(l.target)
                )
                .map((l) => ({ ...l }));

            console.log('Clean graph nodes:', cleanNodes.length);
            console.log('Safe graph links:', safeLinks.length);

            setGraphData({
                nodes: cleanNodes,
                links: safeLinks,
            });

            // --- 2. TRAITEMENT DE LA TIMELINE ---

            const rawEvents = Array.isArray(timelineRes?.events)
                ? timelineRes.events
                : [];

            console.log('Raw events length:', rawEvents.length);
            console.log('Raw events sample:', rawEvents[0]);

            if (!rawEvents.length) {
                console.warn('Aucun événement de timeline trouvé pour ce caseId.');
                setTimelineData({ nodes: [] });
                return;
            }

            // On transforme chaque TimelineEvent plat en "nœud" CaseEvent pour Timeline.jsx
            const nodes = rawEvents.map((evt, idx) => {
                let cleanTitle = evt.title || '';
                if (cleanTitle.includes('_')) {
                    // on ne garde que la partie avant le premier underscore (suffixe _YYYY-MM-DD)
                    cleanTitle = cleanTitle.split('_')[0];
                }

                return {
                    id: evt.id || `evt_${idx}`,
                    group: 'CaseEvent',
                    date: evt.date,
                    title: cleanTitle,
                    label: cleanTitle,
                    eventtype: evt.type,
                    po_number: evt.po_number,
                    description: evt.description,
                    is_criminal: evt.criminal,
                    is_funding: evt.funding,
                    is_transparency: evt.transparency,
                    is_doc_production: evt.doc_production,
                };
            });

            setTimelineData({ nodes });
        } catch (err) {
            setError(
                "Erreur de synchronisation : vérifiez que FastAPI et Neo4j sont opérationnels."
            );
            console.error('Dashboard Sync Error:', err);
        } finally {
            setLoading(false);
        }
    }, [caseId]);

    // Chargement automatique au montage
    useEffect(() => {
        fetchData();
    }, [fetchData]);

    return (
        <div className="min-h-screen bg-slate-50 font-sans text-slate-900">
            {/* Barre de navigation supérieure */}
            <nav className="bg-slate-900 text-white p-4 shadow-xl flex justify-between items-center sticky top-0 z-50">
                <div className="flex items-center gap-3">
                    <div className="bg-blue-600 p-2 rounded-xl shadow-lg shadow-blue-900/20">
                        <Activity size={22} className="text-white" />
                    </div>
                    <div>
                        <span className="font-black tracking-tighter text-xl block leading-none">
                            BA7ATH
                        </span>
                        <span className="text-[10px] text-slate-400 uppercase tracking-widest font-bold">
                            OSINT Nexus
                        </span>
                    </div>
                </div>

                {/* Recherche d'affaire */}
                <div className="flex gap-2">
                    <input
                        className="bg-slate-800 border-slate-700 rounded-lg px-4 py-2 text-sm focus:ring-2 focus:ring-blue-500 w-80 transition-all outline-none border hover:border-slate-500"
                        value={caseId}
                        onChange={(e) => setCaseId(e.target.value)}
                        placeholder="ID de l'affaire (ex: ICSID ARB/23/18)..."
                    />
                    <button
                        onClick={fetchData}
                        disabled={loading}
                        className="bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 p-2 rounded-lg transition-all shadow-lg active:scale-95 flex items-center justify-center min-w-[40px]"
                    >
                        {loading ? (
                            <Loader2 size={18} className="animate-spin" />
                        ) : (
                            <Search size={18} />
                        )}
                    </button>
                </div>
            </nav>

            <main className="max-w-[1800px] mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-8">
                {/* COLONNE GAUCHE : Cartographie Réseau */}
                <div className="lg:col-span-8 flex flex-col gap-4">
                    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col min-h-[650px] overflow-hidden relative">
                        <div className="p-4 border-b border-slate-100 flex justify-between items-center bg-slate-50/50">
                            <h2 className="font-bold text-slate-700 flex items-center gap-2">
                                <Activity size={16} className="text-blue-500" />
                                Cartographie des Liaisons
                            </h2>
                            <span className="text-[10px] font-bold bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full uppercase tracking-wider">
                                Interface interactive
                            </span>
                        </div>

                        <div className="flex-1 relative">
                            {loading ? (
                                <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-50/80 z-10">
                                    <Loader2 className="w-12 h-12 text-blue-600 animate-spin mb-4" />
                                    <p className="text-slate-500 font-medium italic animate-pulse">
                                        Extraction des relations depuis Neo4j...
                                    </p>
                                </div>
                            ) : (
                                <NetworkGraph data={graphData} />
                            )}
                        </div>
                    </div>
                </div>

                {/* COLONNE DROITE : Chronologie */}
                <div className="lg:col-span-4 h-[calc(100vh-120px)] flex flex-col">
                    <div className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col h-full overflow-hidden">
                        <div className="p-4 border-b border-slate-100 sticky top-0 bg-white z-10 flex justify-between items-center">
                            <h2 className="text-slate-800 font-bold flex items-center gap-2 text-lg">
                                Chronologie
                            </h2>

                            <div className="flex items-center gap-2">
                                <select
                                    value={activeFilter}
                                    onChange={(e) => setActiveFilter(e.target.value)}
                                    className="text-[11px] bg-slate-50 border border-slate-200 rounded px-2 py-1 text-slate-600"
                                >
                                    <option value="all">Tous</option>
                                    <option value="criminal">Pénal</option>
                                    <option value="funding">Financement</option>
                                    <option value="transparency">Transparence</option>
                                    <option value="doc">Docs</option>
                                </select>

                                <span className="text-[11px] font-mono bg-slate-100 text-slate-500 px-2 py-1 rounded border border-slate-200 uppercase">
                                    {timelineData.nodes.length} entrées
                                </span>
                            </div>
                        </div>

                        <div className="flex-1 overflow-y-auto p-5 custom-scrollbar bg-slate-50/30">
                            {process.env.NODE_ENV === 'development' && timelineRaw && (
                                <details className="mb-4 text-[10px] text-slate-500">
                                    <summary className="cursor-pointer">
                                        Debug timeline (JSON brut)
                                    </summary>
                                    <pre className="whitespace-pre-wrap max-h-64 overflow-auto bg-slate-100 p-2 rounded">
                                        {JSON.stringify(timelineRaw, null, 2)}
                                    </pre>
                                </details>
                            )}

                            {error && (
                                <div className="bg-red-50 text-red-600 p-4 rounded-xl text-xs flex gap-3 border border-red-100 mb-6 shadow-sm">
                                    <AlertCircle size={18} className="shrink-0" />
                                    <p className="font-medium leading-relaxed">{error}</p>
                                </div>
                            )}

                            {loading ? (
                                <div className="space-y-8 pt-4">
                                    {[1, 2, 3, 4, 5].map((n) => (
                                        <div key={n} className="animate-pulse flex gap-4">
                                            <div className="rounded-full bg-slate-200 h-10 w-10 shrink-0" />
                                            <div className="flex-1 space-y-3 py-1">
                                                <div className="h-2 bg-slate-200 rounded w-1/3" />
                                                <div className="h-3 bg-slate-200 rounded w-full" />
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            ) : (
                                <Timeline data={timelineData} activeFilter={activeFilter} />
                            )}
                        </div>
                    </div>
                </div>
            </main>
        </div>
    );
};

export default Dashboard;