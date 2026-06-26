// src/components/NetworkGraph.jsx
import React, {
    useRef,
    useCallback,
    useState,
    useEffect,
    useMemo,
} from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { forceCollide } from 'd3-force';
import {
    ZoomIn,
    ZoomOut,
    Maximize,
    ShieldAlert,
    DollarSign,
    Eye,
    LayoutGrid,
    Info,
} from 'lucide-react';

const THEME = {
    Case: '#0f172a',
    Organization: '#2563eb',
    Person: '#d97706',
    CaseEvent: '#059669',
    default: '#94a3b8',
    link: '#cbd5e1',
};

// Liens plus visibles
const LINK_COLOR = '#ffffff';

// TEST VISUEL: flèches vert fluo
const ARROW_COLOR = '#00ff00';

const FILTERS = [
    {
        id: 'all',
        label: 'Vue Totale',
        description: 'Tous les nœuds et relations',
        icon: <LayoutGrid size={14} />,
        color: 'bg-slate-800',
    },
    {
        id: 'criminal',
        label: 'Pénal',
        description: 'Événements et acteurs marqués comme pénal',
        icon: <ShieldAlert size={14} />,
        color: 'bg-red-700',
    },
    {
        id: 'funding',
        label: 'Finances',
        description: 'Flux de financement et avances de frais',
        icon: <DollarSign size={14} />,
        color: 'bg-amber-700',
    },
    {
        id: 'transparency',
        label: 'Transparence',
        description: 'Publication, caviardage, confidentialité',
        icon: <Eye size={14} />,
        color: 'bg-emerald-700',
    },
];

const LEGEND_ITEMS = [
    { id: 'Case', label: 'Affaire / Procédure', color: THEME.Case },
    { id: 'CaseEvent', label: 'Événement de procédure', color: THEME.CaseEvent },
    { id: 'Organization', label: 'Organisation / Cabinet', color: THEME.Organization },
    { id: 'Person', label: 'Personne', color: THEME.Person },
];

const NetworkGraph = ({ data }) => {
    console.log('RENDER NetworkGraph (ACTIVE FILE)', new Date().toISOString());

    const graphRef = useRef(null);
    const containerRef = useRef(null);

    const [activeFilter, setActiveFilter] = useState('all');
    const [hoverNode, setHoverNode] = useState(null);
    const [isDragging, setIsDragging] = useState(false);

    // Filtrage + dédoublonnage
    const processedData = useMemo(() => {
        if (!data || !Array.isArray(data.nodes)) {
            return { nodes: [], links: [] };
        }

        const filteredNodes = data.nodes.filter((n) => {
            if (!n) return false;
            if (activeFilter === 'all' || n.group === 'Case') return true;
            if (activeFilter === 'criminal') return !!n.is_criminal;
            if (activeFilter === 'funding') return !!n.is_funding;
            if (activeFilter === 'transparency') return !!n.is_transparency;
            return false;
        });

        const uniqueNodes = Array.from(
            new Map(filteredNodes.map((n) => [n.id, n])).values()
        );
        const nodeIds = new Set(uniqueNodes.map((n) => n.id));

        const rawLinks = Array.isArray(data.links) ? data.links : [];
        const filteredLinks = rawLinks
            .map((l) => {
                if (!l) return null;
                const s = typeof l.source === 'object' ? l.source.id : l.source;
                const t = typeof l.target === 'object' ? l.target.id : l.target;
                if (!nodeIds.has(s) || !nodeIds.has(t)) return null;
                return { ...l, source: s, target: t };
            })
            .filter(Boolean);

        console.log('processedData size', uniqueNodes.length, filteredLinks.length);

        return { nodes: uniqueNodes, links: filteredLinks };
    }, [data, activeFilter]);

    const hasData = processedData.nodes && processedData.nodes.length > 0;

    // Forces + zoom auto
    useEffect(() => {
        if (graphRef.current && processedData.nodes.length > 0) {
            const fg = graphRef.current;
            fg.d3Force('charge')?.strength(-5000);
            fg.d3Force('link')?.distance(250);
            fg.d3Force('collide', forceCollide(90));

            const timeout = setTimeout(() => {
                try {
                    fg.zoomToFit(600, 80);
                } catch {
                    // ignore
                }
            }, 500);

            return () => clearTimeout(timeout);
        }
    }, [processedData]);

    const handleZoomIn = useCallback(() => {
        const fg = graphRef.current;
        if (!fg) return;
        const currentZoom = fg.zoom();
        fg.zoom(currentZoom * 1.2, 300);
    }, []);

    const handleZoomOut = useCallback(() => {
        const fg = graphRef.current;
        if (!fg) return;
        const currentZoom = fg.zoom();
        fg.zoom(currentZoom / 1.2, 300);
    }, []);

    const handleFit = useCallback(() => {
        const fg = graphRef.current;
        if (!fg) return;
        fg.zoomToFit(600, 80);
    }, []);

    const handleCenterCase = useCallback(() => {
        const fg = graphRef.current;
        if (!fg) return;
        const caseNode = processedData.nodes.find((n) => n.group === 'Case');
        if (
            caseNode &&
            Number.isFinite(caseNode.x) &&
            Number.isFinite(caseNode.y)
        ) {
            fg.centerAt(caseNode.x, caseNode.y, 600);
            fg.zoom(1.2, 600);
        }
    }, [processedData.nodes]);

    const paintNode = useCallback(
        (node, ctx, globalScale) => {
            if (
                !Number.isFinite(node.x) ||
                !Number.isFinite(node.y) ||
                !Number.isFinite(globalScale)
            ) {
                return;
            }

            const isHovered = hoverNode && hoverNode.id === node.id;
            const radius = isHovered ? 13 : 9;
            const fontSize = 13 / globalScale;

            if (node.group === 'Case') {
                const haloRadius = radius * 2;
                const gradient = ctx.createRadialGradient(
                    node.x,
                    node.y,
                    radius,
                    node.x,
                    node.y,
                    haloRadius
                );
                gradient.addColorStop(0, 'rgba(59,130,246,0.35)');
                gradient.addColorStop(1, 'rgba(59,130,246,0)');
                ctx.beginPath();
                ctx.arc(node.x, node.y, haloRadius, 0, 2 * Math.PI, false);
                ctx.fillStyle = gradient;
                ctx.fill();
            }

            ctx.beginPath();
            ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI, false);
            ctx.fillStyle = THEME[node.group] || THEME.default;
            ctx.fill();
            ctx.strokeStyle = isHovered ? '#38bdf8' : '#ffffff';
            ctx.lineWidth = (isHovered ? 2.5 : 2) / globalScale;
            ctx.stroke();

            const shouldShowLabel =
                isHovered || activeFilter !== 'all' || globalScale > 1.3;

            if (shouldShowLabel) {
                const label =
                    node.label || node.title || node.name || node.id || '';
                const displayLabel =
                    label.length > 40 ? `${label.substring(0, 37)}…` : label;

                ctx.font = `600 ${fontSize}px "Inter", system-ui, -apple-system, sans-serif`;
                ctx.textAlign = 'center';
                ctx.textBaseline = 'top';

                const textWidth = ctx.measureText(displayLabel).width;
                const paddingX = 4;
                const paddingY = 2;
                const rectWidth = textWidth + paddingX * 2;
                const rectHeight = fontSize + paddingY * 2;
                const rectX = node.x - rectWidth / 2;
                const rectY = node.y + radius + 4;

                ctx.fillStyle = 'rgba(15,23,42,0.92)';
                if (ctx.roundRect) {
                    ctx.beginPath();
                    ctx.roundRect(rectX, rectY, rectWidth, rectHeight, 4);
                    ctx.fill();
                } else {
                    ctx.fillRect(rectX, rectY, rectWidth, rectHeight);
                }

                ctx.fillStyle = '#e5e7eb';
                ctx.fillText(displayLabel, node.x, rectY + paddingY);
            }
        },
        [hoverNode, activeFilter]
    );

    // Liens plus épais pour être bien visibles
    // =================== paintLink ===================
    const paintLink = useCallback((link, ctx, globalScale) => {
        if (
            !link.source ||
            !link.target ||
            !Number.isFinite(link.source.x) ||
            !Number.isFinite(link.source.y) ||
            !Number.isFinite(link.target.x) ||
            !Number.isFinite(link.target.y) ||
            !Number.isFinite(globalScale)
        ) {
            return;
        }

        // Ligne très visible
        const lineWidth = 3 / globalScale;
        ctx.save();
        ctx.lineWidth = lineWidth;
        ctx.strokeStyle = LINK_COLOR;   // '#ffffff'
        ctx.globalAlpha = 0.95;

        ctx.beginPath();
        ctx.moveTo(link.source.x, link.source.y);
        ctx.lineTo(link.target.x, link.target.y);
        ctx.stroke();
        ctx.restore();
    }, []);
    // =================== /paintLink ===================

    const handleNodeHover = useCallback((node) => {
        setHoverNode(node || null);
    }, []);

    // =================== RETURN ===================
    return (
        <div
            ref={containerRef}
            style={{
                width: '100%',
                height: '650px',
                border: '4px solid magenta',
                position: 'relative',
            }}
        >
            {/* Barre de filtres / HUD */}
            <div className="absolute top-4 left-4 z-30 flex flex-col gap-3">
                <div className="flex gap-2 bg-slate-900/95 border border-slate-700/80 p-1.5 rounded-2xl shadow-2xl backdrop-blur">
                    {FILTERS.map((f) => (
                        <button
                            key={f.id}
                            onClick={() => setActiveFilter(f.id)}
                            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-xl text-[11px] font-semibold tracking-tight transition-all ${activeFilter === f.id
                                    ? `${f.color} text-white shadow-lg shadow-black/40`
                                    : 'text-slate-300 hover:bg-slate-800/80'
                                }`}
                        >
                            {f.icon}
                            <span>{f.label}</span>
                        </button>
                    ))}
                </div>

                <div className="hidden md:flex items-center gap-2 bg-slate-900/80 border border-slate-800 px-3 py-1.5 rounded-xl text-[11px] text-slate-300 backdrop-blur">
                    <Info size={12} className="text-slate-400" />
                    <span className="truncate max-w-xs">
                        {FILTERS.find((f) => f.id === activeFilter)?.description}
                    </span>
                </div>
            </div>

            {/* Légende des couleurs */}
            <div className="absolute bottom-4 left-4 z-30 bg-slate-900/90 border border-slate-800 px-3 py-2 rounded-2xl shadow-2xl backdrop-blur hidden sm:flex flex-col gap-2">
                <div className="flex items-center justify-between gap-3 text-[11px] text-slate-300">
                    <span className="font-semibold tracking-tight">
                        Légende du graphe
                    </span>
                    <span className="text-[10px] text-slate-500">
                        {processedData.nodes.length} nœuds · {processedData.links.length} liens
                    </span>
                </div>
                <div className="flex flex-wrap gap-2">
                    {LEGEND_ITEMS.map((item) => (
                        <div
                            key={item.id}
                            className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-slate-800/80 border border-slate-700"
                        >
                            <span
                                className="w-2 h-2 rounded-full"
                                style={{ backgroundColor: item.color }}
                            />
                            <span className="text-[10px] text-slate-200">
                                {item.label}
                            </span>
                        </div>
                    ))}
                </div>
            </div>

            {/* Boutons de contrôle du graphe */}
            <div className="absolute bottom-4 right-4 z-30 flex flex-col gap-2 bg-slate-900/90 border border-slate-800 p-1.5 rounded-2xl shadow-2xl backdrop-blur">
                <button
                    type="button"
                    onClick={handleZoomIn}
                    className="p-1.5 rounded-xl hover:bg-slate-800 text-slate-200 transition-colors"
                    title="Zoom avant"
                >
                    <ZoomIn size={16} />
                </button>
                <button
                    type="button"
                    onClick={handleZoomOut}
                    className="p-1.5 rounded-xl hover:bg-slate-800 text-slate-200 transition-colors"
                    title="Zoom arrière"
                >
                    <ZoomOut size={16} />
                </button>
                <button
                    type="button"
                    onClick={handleFit}
                    className="p-1.5 rounded-xl hover:bg-slate-800 text-slate-200 transition-colors"
                    title="Ajuster au viewport"
                >
                    <Maximize size={16} />
                </button>
                <button
                    type="button"
                    onClick={handleCenterCase}
                    className="p-1.5 rounded-xl hover:bg-slate-800 text-slate-200 transition-colors text-[10px] font-semibold"
                    title="Centrer sur l'affaire"
                >
                    CASE
                </button>
            </div>

            {/* HUD de survol */}
            {hoverNode && (
                <div className="pointer-events-none absolute left-1/2 -translate-x-1/2 bottom-4 z-30 max-w-md">
                    <div className="bg-slate-900/95 border border-slate-700 rounded-2xl px-4 py-3 shadow-2xl backdrop-blur">
                        <div className="flex items-center justify-between gap-3 mb-1.5">
                            <div className="flex items-center gap-2">
                                <span
                                    className="w-2.5 h-2.5 rounded-full"
                                    style={{
                                        backgroundColor:
                                            THEME[hoverNode.group] || THEME.default,
                                    }}
                                />
                                <span className="text-[11px] uppercase tracking-[0.18em] text-slate-400 font-semibold">
                                    {hoverNode.group || 'Node'}
                                </span>
                            </div>
                            <span className="text-[10px] text-slate-500 font-mono">
                                {hoverNode.id}
                            </span>
                        </div>
                        <div className="text-sm font-semibold text-slate-50 truncate">
                            {hoverNode.label ||
                                hoverNode.title ||
                                hoverNode.name ||
                                'Sans titre'}
                        </div>
                        {hoverNode.description && (
                            <div className="mt-1.5 text-[11px] text-slate-300 line-clamp-2">
                                {hoverNode.description}
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* État "aucune donnée" */}
            {!hasData && (
                <div className="absolute inset-0 flex flex-col items-center justify-center text-slate-500 text-sm z-20 bg-slate-950">
                    <p className="font-medium mb-1">
                        Aucun graphe à afficher pour cette affaire.
                    </p>
                    <p className="text-xs text-slate-400">
                        Vérifiez que l’ingestion Neo4j est complète ou changez d’ID d’affaire.
                    </p>
                </div>
            )}

            <ForceGraph2D
                ref={graphRef}
                graphData={processedData}
                nodeCanvasObject={paintNode}
                // IMPORTANT: on enlève "replace" pour laisser aussi le rendu par défaut si nécessaire
                // linkCanvasObjectMode={() => 'replace'}
                linkCanvasObject={paintLink}
                linkDirectionalArrowLength={10}
                linkDirectionalArrowRelPos={0.9}
                linkDirectionalArrowColor={() => ARROW_COLOR}
                nodeRelSize={6}
                onNodeHover={handleNodeHover}
                onNodeDragStart={() => setIsDragging(true)}
                onNodeDragEnd={() => setIsDragging(false)}
                cooldownTicks={120}
                enableNodeDrag={true}
                warmupTicks={40}
                backgroundColor="#ff0000"
            />
        </div>
    );
};

export default NetworkGraph;