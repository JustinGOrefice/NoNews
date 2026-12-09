import { Href, Link } from 'expo-router';
import { openBrowserAsync, WebBrowserPresentationStyle } from 'expo-web-browser';
import { type ComponentProps } from 'react';
import { Alert, Linking } from 'react-native';

type Props = Omit<ComponentProps<typeof Link>, 'href'> & { href: Href & string };

const WEB = /^https?:/i;

/**
 * Open an address outside the app, on iOS and Android. Web pages open in the in-app browser,
 * which takes only http and https: anything else (mailto:) goes to the app that handles it
 * (#170). If nothing can open it, the reader sees the address instead of nothing.
 */
export async function openExternal(href: string): Promise<void> {
  try {
    if (WEB.test(href)) {
      await openBrowserAsync(href, { presentationStyle: WebBrowserPresentationStyle.AUTOMATIC });
    } else {
      await Linking.openURL(href);
    }
  } catch {
    Alert.alert('Couldn’t open the link', href.replace(/^mailto:/i, ''));
  }
}

export function ExternalLink({ href, ...rest }: Props) {
  return (
    <Link
      target="_blank"
      {...rest}
      href={href}
      onPress={async (event) => {
        if (process.env.EXPO_OS !== 'web') {
          // Not the default (the system browser): see openExternal.
          event.preventDefault();
          await openExternal(href);
        }
      }}
    />
  );
}
