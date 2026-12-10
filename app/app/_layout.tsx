import React from 'react';
import { View } from 'react-native';
import { Pressable } from 'react-native';
import { Stack, useRouter } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { StatusBar } from 'expo-status-bar';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { useFonts, Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold } from '@expo-google-fonts/inter';
import { Fraunces_600SemiBold, Fraunces_700Bold } from '@expo-google-fonts/fraunces';
import { ThemeProvider, fonts, useTheme } from '../src/theme';
import { AuthProvider } from '../src/auth';
import { Loading } from '../src/ui';

function BackButton() {
  const router = useRouter();
  const { c } = useTheme();
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel="Go back"
      onPress={() => (router.canGoBack() ? router.back() : router.replace('/'))}
      style={({ hovered }: any) => ({ flexDirection: 'row', alignItems: 'center', gap: 4, paddingVertical: 6, paddingHorizontal: 8, borderRadius: 10, backgroundColor: hovered ? c.surfaceMuted : 'transparent' })}
    >
      <Feather name="arrow-left" size={20} color={c.text} />
    </Pressable>
  );
}

function RootStack() {
  const { c, dark } = useTheme();
  return (
    <>
      <StatusBar style={dark ? 'light' : 'dark'} />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: c.bg },
          headerTintColor: c.text,
          headerTitleStyle: { fontFamily: fonts.semibold, fontSize: 16 },
          headerShadowVisible: false,
          headerLeft: () => <BackButton />,
          contentStyle: { backgroundColor: c.bg },
        }}
      >
        <Stack.Screen name="index" options={{ headerShown: false }} />
        <Stack.Screen name="welcome" options={{ headerShown: false }} />
        <Stack.Screen name="onboarding" options={{ headerShown: false }} />
        <Stack.Screen name="login" options={{ title: 'Log in' }} />
        <Stack.Screen name="register" options={{ title: 'Create your account' }} />
        <Stack.Screen name="(tabs)" options={{ headerShown: false, headerLeft: undefined }} />
        <Stack.Screen name="class/[topicId]" options={{ title: 'Class' }} />
        <Stack.Screen name="review" options={{ title: 'Daily review' }} />
        <Stack.Screen name="paywall" options={{ title: 'IELTS Pass', presentation: 'modal' }} />
        <Stack.Screen name="notebook" options={{ title: "Notebook" }} />
        <Stack.Screen name="avatar-lab" options={{ title: "Expressions" }} />
      </Stack>
    </>
  );
}

export default function Root() {
  const [loaded] = useFonts({ Inter_400Regular, Inter_500Medium, Inter_600SemiBold, Inter_700Bold, Fraunces_600SemiBold, Fraunces_700Bold });
  return (
    <SafeAreaProvider>
      <ThemeProvider>
        <AuthProvider>
          {loaded ? <RootStack /> : <View style={{ flex: 1 }}><Loading /></View>}
        </AuthProvider>
      </ThemeProvider>
    </SafeAreaProvider>
  );
}
