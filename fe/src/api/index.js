import axios from 'axios';

const API_BASE = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE,
});

export const getFeatures = () => api.get('/features');

export const getFeatureInfo = (type) => api.get(`/features/${type}`);

export const extractFeature = (type, file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post(`/features/${type}/extract`, formData);
};

export const searchSimilar = (file, featureType = 'histogram', topK = 5) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post(`/search?feature_type=${featureType}&top_k=${topK}`, formData);
};

export const searchMultiFeature = (file, options) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('top_k', options.topK);
  formData.append('use_histogram', options.useHistogram);
  formData.append('use_shape', options.useShape);
  formData.append('use_texture', options.useTexture);
  formData.append('use_color_moments', options.useColorMoments);
  formData.append('use_hog', options.useHog);
  formData.append('weight_histogram', options.weightHistogram);
  formData.append('weight_shape', options.weightShape);
  formData.append('weight_texture', options.weightTexture);
  formData.append('weight_color_moments', options.weightColorMoments);
  formData.append('weight_hog', options.weightHog);
  return api.post('/search', formData);
};

export const getStats = () => api.get('/features/stats/all');

export const preprocessDemo = (file) => {
  const formData = new FormData();
  formData.append('file', file);
  return api.post('/preprocess/demo', formData);
};

export default api;
