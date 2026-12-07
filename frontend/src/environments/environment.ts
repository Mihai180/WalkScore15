// Configurație producție (ng build). Cheia ArcGIS din frontend trebuie restricționată
// în ArcGIS Location Platform (referreri permiși + doar privilegiul Basemaps).
export const environment = {
  production: true,
  apiUrl: '/api',
  arcgisApiKey: '',
};
