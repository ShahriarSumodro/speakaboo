import { Platform } from 'react-native';
import * as SecureStore from 'expo-secure-store';

/** Small key-value store: localStorage on the web, the OS secure store on phones. */
export const storage = {
  async get(key: string): Promise<string | null> {
    try {
      if (Platform.OS === 'web') return globalThis.localStorage?.getItem(`speakaboo_${key}`) ?? null;
      return await SecureStore.getItemAsync(`speakaboo_${key}`);
    } catch (e) {
      console.warn('storage.get failed', key, e);
      return null;
    }
  },
  async set(key: string, value: string): Promise<void> {
    try {
      if (Platform.OS === 'web') globalThis.localStorage?.setItem(`speakaboo_${key}`, value);
      else await SecureStore.setItemAsync(`speakaboo_${key}`, value);
    } catch (e) {
      console.warn('storage.set failed', key, e);
    }
  },
  async remove(key: string): Promise<void> {
    try {
      if (Platform.OS === 'web') globalThis.localStorage?.removeItem(`speakaboo_${key}`);
      else await SecureStore.deleteItemAsync(`speakaboo_${key}`);
    } catch (e) {
      console.warn('storage.remove failed', key, e);
    }
  },
};
