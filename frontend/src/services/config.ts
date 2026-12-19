// The only place that knows where the API lives. Development: Vite proxy. Docker: Nginx.
export const API_BASE: string = import.meta.env.VITE_API_BASE ?? "/api/v1";
