import { FlatList, StyleSheet, View } from 'react-native';

import { ExternalLink } from '@/components/external-link';
import { ThemedText } from '@/components/themed-text';
import { ThemedView } from '@/components/themed-view';
import { MaxContentWidth, Spacing } from '@/constants/theme';
import { usePageTitle } from '@/hooks/use-page-title';
import { LICENCES_FILE_URL } from '@/lib/api';
import { LICENCES, type Licences, type PackageLicence } from '@/lib/licences';

/**
 * The licences of the packages the app is built from, which MIT, BSD, ISC and Apache-2.0 ask to
 * go with every copy (#429). The iOS and Android apps have the list built in, so it shows with
 * no connection; the web version serves it as a file instead.
 */
export default function LicencesScreen() {
  usePageTitle('Open-source licences');
  return (
    <ThemedView style={styles.flex}>
      {LICENCES ? (
        <FlatList
          data={LICENCES.packages}
          keyExtractor={(pkg) => `${pkg.name}@${pkg.version}`}
          renderItem={({ item }) => <Package pkg={item} texts={LICENCES?.texts ?? []} />}
          ListHeaderComponent={<Intro licences={LICENCES} />}
          contentContainerStyle={styles.content}
        />
      ) : (
        <View style={styles.content}>
          <ThemedText type="small">
            The web version keeps the licences of the packages it’s built from in a file of their
            own.
          </ThemedText>
          {LICENCES_FILE_URL && (
            <ExternalLink href={LICENCES_FILE_URL}>
              <ThemedText type="linkPrimary">Open-source licences</ThemedText>
            </ExternalLink>
          )}
        </View>
      )}
    </ThemedView>
  );
}

function Intro({ licences }: { licences: Licences }) {
  return (
    <View style={styles.section}>
      <ThemedText type="small">
        NoNews is built on {licences.packages.length} open-source packages, listed below after the
        notices of code kept in its own files. Each package gives its name, version and licence,
        then the licence and notice files it comes with. The list counts every package the app
        installs that is not only a development tool, so it includes build tools that are not in the
        app.
      </ThemedText>
      <ThemedText type="code" selectable>
        {licences.notices}
      </ThemedText>
    </View>
  );
}

function Package({ pkg, texts }: { pkg: PackageLicence; texts: string[] }) {
  return (
    <View style={styles.section}>
      <ThemedText type="smallBold">
        {pkg.name} {pkg.version} ({pkg.license})
      </ThemedText>
      {pkg.texts.length > 0 ? (
        pkg.texts.map((place) => (
          <ThemedText key={place} type="code" themeColor="textSecondary" selectable>
            {texts[place]}
          </ThemedText>
        ))
      ) : (
        <ThemedText type="small" themeColor="textSecondary">
          The package has no licence file. Its package.json gives its licence as {pkg.license}.
        </ThemedText>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  content: {
    padding: Spacing.three,
    paddingBottom: Spacing.six,
    gap: Spacing.four,
    width: '100%',
    maxWidth: MaxContentWidth,
    alignSelf: 'center',
  },
  section: { gap: Spacing.two },
});
