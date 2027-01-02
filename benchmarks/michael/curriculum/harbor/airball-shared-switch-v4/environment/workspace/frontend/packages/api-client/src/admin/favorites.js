// Admin client for favorites: /api/favorites (list, replace), /api/favorites/sports and /api/favorites/undo (T-073).
// Every call returns the same payload: { favorites, channels, undo, revision } (sports and undo add `added` / `undone`).
import { request } from '../index.js';

export const favorites = {
  list: () => request('/api/favorites'),
  replace: (channels) => request('/api/favorites', { method: 'PUT', body: { favorites: channels } }),
  favoriteSports: () => request('/api/favorites/sports', { method: 'POST', body: {} }),
  undo: () => request('/api/favorites/undo', { method: 'POST', body: {} }),
};
