import { Platform } from 'react-native';

/**
 * Reanimated `entering` animations can leave elements stuck at
 * `visibility: hidden` on web. Use them on native only.
 */
export function enterAnim<T>(anim: T): T | undefined {
  return Platform.OS === 'web' ? undefined : anim;
}
