import axios from 'axios';

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1';

export const InvestigationService = {
    getTimeline: async (caseId) => {
        const encodedId = encodeURIComponent(caseId);
        const response = await axios.get(`${API_BASE_URL}/timeline/${encodedId}/master`);
        return response.data;
    },
    // Note: On ajoutera getGraph ici une fois le endpoint prêt côté Python
};