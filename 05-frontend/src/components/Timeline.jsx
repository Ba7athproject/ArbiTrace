import React, { useMemo } from 'react';
import { Calendar, AlertCircle } from 'lucide-react';

const formatDate = (value) => {
    if (!value) return '';
    // Accepte "2025-06-04" ou déjà une date lisible
    const d = new Date(value);
    if (Number.isNaN(d.getTime())) return value;
    return d.toLocaleDateString('fr-FR', {
        year: 'numeric',
        month: 'short',
        day: '2-digit',
    });
};

const getEventLabel = (event) => {
    // Priorité au titre s’il existe, sinon label, sinon eventtype
    return (
        event.title ||
        event.label ||
        event.eventtype ||
        'Événement de procédure'
    );
};

const Timeline = ({ data, activeFilter }) => {
    const events = useMemo(() => {
        const rawNodes = data?.nodes || [];

        return rawNodes
            // Normalisation: accepter group === 'CaseEvent' ou label CaseEvent
            .filter((n) => {
                if (!n) return false;
                if (n.group === 'CaseEvent') return true;
                if (Array.isArray(n.labels) && n.labels.includes('CaseEvent')) return true;
                return false;
            })
            // S’assurer qu’on a une date exploitable
            .filter((n) => n.date)
            // Mapping pour uniformiser les props attendues par le rendu
            .map((n) => {
                const props = n.properties || n;
                return {
                    ...props,
                    id: n.id || props.id,
                    date: props.date || n.date,
                    label: props.title || props.label || props.eventtype,
                    po_number: props.ponumber || props.po_number,
                    is_criminal: props.is_criminal ?? props.iscriminal ?? n.is_criminal,
                    is_funding: props.is_funding ?? props.isfunding ?? n.is_funding,
                    is_transparency:
                        props.is_transparency ?? props.istransparency ?? n.is_transparency,
                    is_doc_production:
                        props.is_doc_production ?? props.isdocproduction ?? n.is_doc_production,
                };
            })
            // Filtrage par type d’événement
            .filter((e) => {
                if (activeFilter === 'all') return true;
                if (activeFilter === 'criminal') return !!e.is_criminal;
                if (activeFilter === 'funding') return !!e.is_funding;
                if (activeFilter === 'transparency') return !!e.is_transparency;
                if (activeFilter === 'doc') return !!e.is_doc_production;
                return true;
            })
            // Tri chronologique ascendant
            .sort(
                (a, b) =>
                    new Date(a.date).getTime() - new Date(b.date).getTime()
            );
    }, [data, activeFilter]);

    if (!events.length) {
        return (
            <div className="p-10 text-slate-400 italic text-sm flex items-center gap-2">
                <AlertCircle size={14} />
                <span>Aucun événement à afficher.</span>
            </div>
        );
    }

    return (
        <div className="h-full overflow-y-auto p-4 bg-slate-50 border-r border-slate-200">
            <h3 className="text-xs font-black text-slate-400 uppercase tracking-widest mb-6 flex items-center gap-2">
                <Calendar size={14} /> Chronologie Ba7ath
            </h3>

            <div className="relative border-l-2 border-slate-200 ml-4 py-4">
                {events.map((event, idx) => (
                    <div key={event.id || idx} className="mb-10 ml-8 relative">
                        <span className="absolute left-[-41px] top-1 w-5 h-5 rounded-full border-4 border-white bg-blue-600 shadow-sm" />

                        <div className="bg-white p-5 rounded-2xl shadow-sm border border-slate-100">
                            <div className="flex justify-between items-start mb-3 gap-2">
                                <time className="text-[11px] font-black text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                                    {formatDate(event.date)}
                                </time>

                                {event.po_number && (
                                    <span className="text-[10px] font-bold text-slate-400 whitespace-nowrap">
                                        #PO {event.po_number}
                                    </span>
                                )}
                            </div>

                            <h4 className="text-sm font-bold text-slate-800 leading-snug">
                                {getEventLabel(event)}
                            </h4>

                            {event.description && (
                                <p className="mt-2 text-[11px] text-slate-500 leading-snug">
                                    {event.description}
                                </p>
                            )}

                            <div className="flex flex-wrap items-center gap-2 mt-3">
                                {event.is_criminal && (
                                    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-red-600 bg-red-50 px-2 py-0.5 rounded-full">
                                        <span className="w-2 h-2 rounded-full bg-red-500" />
                                        Pénal
                                    </span>
                                )}

                                {event.is_funding && (
                                    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-amber-700 bg-amber-50 px-2 py-0.5 rounded-full">
                                        <span className="w-2 h-2 rounded-full bg-amber-500" />
                                        Financement / avances de frais
                                    </span>
                                )}

                                {event.is_transparency && (
                                    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                                        <span className="w-2 h-2 rounded-full bg-emerald-500" />
                                        Transparence / caviardage
                                    </span>
                                )}

                                {event.is_doc_production && (
                                    <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-sky-700 bg-sky-50 px-2 py-0.5 rounded-full">
                                        <span className="w-2 h-2 rounded-full bg-sky-500" />
                                        Production de documents
                                    </span>
                                )}
                            </div>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
};

export default Timeline;