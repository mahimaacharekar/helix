import axios from 'axios';

const api = axios.create({
    baseURL: 'http://127.0.0.1:8000',
    timeout: 200000,  // 200s — matches optimized backend pipeline
});

export const searchResearch = async (query, mode = 'executive', filters = {}) => {
    try {
        const response = await api.post('/search/', {
            query,
            mode,
            ...filters
        });
        return response.data;
    } catch (error) {
        console.error("Research API Error:", error);
        throw error;
    }
};

export default api;
