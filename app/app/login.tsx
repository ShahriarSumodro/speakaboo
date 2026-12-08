import React, { useState } from 'react';
import { useRouter } from 'expo-router';
import { useAuth } from '../src/auth';
import { Button, ErrorView, Input, Screen, Stack, Txt } from '../src/ui';

export default function Login() {
  const router = useRouter();
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await signIn(email, password);
      router.replace('/(tabs)');
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={460}>
      <Stack gap={6}>
        <Txt v="h1">Welcome back</Txt>
        <Txt soft>Log in to pick up exactly where you stopped, on any device.</Txt>
      </Stack>
      <Stack gap={14}>
        <Input label="Email" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" autoComplete="email" placeholder="you@example.com" />
        <Input label="Password" value={password} onChangeText={setPassword} secureTextEntry autoComplete="password" placeholder="Your password" onSubmitEditing={submit} />
        {error ? <ErrorView error={error} /> : null}
        <Button label="Log in" full size="lg" loading={busy} disabled={!email || !password} onPress={submit} />
        <Button label="I do not have an account" variant="ghost" onPress={() => router.replace('/register')} />
      </Stack>
    </Screen>
  );
}
