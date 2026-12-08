import React, { useState } from 'react';
import { useRouter } from 'expo-router';
import { useAuth } from '../src/auth';
import { Button, ErrorView, Input, Screen, Stack, Txt } from '../src/ui';

export default function Register() {
  const router = useRouter();
  const { signUp, status, hasAccount } = useAuth();
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const tooShort = password.length > 0 && password.length < 8;

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await signUp(email, password, name);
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
        <Txt v="h1">Create your account</Txt>
        <Txt soft>{status === 'ready' && !hasAccount ? 'Your progress as a guest is kept and saved to this account.' : 'One account for the app and the website.'}</Txt>
      </Stack>
      <Stack gap={14}>
        <Input label="Your name" value={name} onChangeText={setName} autoComplete="name" placeholder="What should we call you?" />
        <Input label="Email" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" autoComplete="email" placeholder="you@example.com" />
        <Input label="Password" value={password} onChangeText={setPassword} secureTextEntry autoComplete="new-password" placeholder="At least 8 characters" onSubmitEditing={submit} />
        {tooShort ? <Txt v="small" faint>Use at least 8 characters.</Txt> : null}
        {error ? <ErrorView error={error} /> : null}
        <Button label="Create account" full size="lg" loading={busy} disabled={!email || password.length < 8} onPress={submit} />
        <Button label="I already have an account" variant="ghost" onPress={() => router.replace('/login')} />
      </Stack>
    </Screen>
  );
}
