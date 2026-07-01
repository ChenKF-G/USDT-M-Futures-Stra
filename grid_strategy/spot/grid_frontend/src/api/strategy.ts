import api from "./http";

export const getStrategies = () => api.get("/strategy/strategies");

export const createStrategy = (data: any) => api.post("/strategy/strategies", data);

export const updateStrategy = (id: number, data: any) =>
  api.post(`/strategy/strategies/${id}/update`, data);

export const deleteStrategy = (id: number) =>
  api.post(`/strategy/strategies/${id}/delete`);