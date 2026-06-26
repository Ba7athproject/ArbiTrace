// normalizeCaseEvents.js

// Détection très tolérante des CaseEvent
const isCaseEventNode = (n) => {
    if (!n) return false;
    if (n.group === 'CaseEvent') return true;
    if (Array.isArray(n.labels) && n.labels.includes('CaseEvent')) return true;
    return false;
};

export const normalizeCaseEvents = (nodes) => {
    const rawNodes = nodes || [];

    return rawNodes
        .filter(isCaseEventNode)
        .map((n) => {
            // Dans beaucoup de exports Neo4j, les propriétés sont dans `properties`
            const props = n.properties || n;

            const id = n.id || props.id;
            const date = props.date;

            return {
                id,
                date,
                sourcedoc: props.sourcedoc,
                eventtype: props.eventtype,
                title: props.title,
                description: props.description,

                // PO number pour les ordonnances
                ponumber: props.ponumber,

                // Flags booléens venant de Neo4j (isfunding, iscriminal, istransparency, isdocproduction)
                is_criminal: Boolean(props.iscriminal),
                is_funding: Boolean(props.isfunding),
                is_transparency: Boolean(props.istransparency),
                is_doc_production: Boolean(props.isdocproduction),

                // Fallback label pour l’affichage
                label:
                    props.title ||
                    props.eventtype ||
                    props.id ||
                    'Événement de procédure',
            };
        })
        // On garde uniquement les events avec date pour la timeline
        .filter((e) => !!e.date)
        // Tri chronologique ascendant
        .sort(
            (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
        );
};