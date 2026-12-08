import React, { useState } from 'react';
import { useRouter } from 'expo-router';
import { api } from '../src/api';
import { useAuth } from '../src/auth';
import { useAsync } from '../src/lib/useAsync';
import { Badge, Button, Card, Chip, ErrorView, Input, Loading, Row, Screen, Stack, Txt } from '../src/ui';
import { Pressable, View } from 'react-native';
import { useTheme } from '../src/theme';

export default function Paywall() {
  const { c } = useTheme();
  const router = useRouter();
  const { userId, hasAccount } = useAuth();
  const { data, error, loading, reload } = useAsync(() => api.plans(), []);
  const [selected, setSelected] = useState('');
  const [gateway, setGateway] = useState('bkash');
  const [trx, setTrx] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [err, setErr] = useState<unknown>(null);

  const passes: any[] = data?.passes ?? [];
  const pick = selected || data?.recommended_pass || passes[0]?.id || '';
  const number = data?.manual_payment?.[gateway];

  const paySandbox = async () => {
    setBusy(true);
    setErr(null);
    try {
      const co = await api.checkout({ user_id: userId, gateway, purpose: pick });
      await api.verify({ payment_id: co.payment_id, gateway, verification_token: 'sandbox_verified' });
      setMessage('Test pass activated. Reopen the journey to see it.');
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };
  const submitTrx = async () => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api.manualTrx({ trx_id: trx.trim(), gateway, purpose: pick });
      setMessage(r.message ?? 'Submitted. We will check it shortly and unlock your pass.');
      setTrx('');
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={640}>
      <Stack gap={6}>
        <Badge label="IELTS Pass" tone="accent" icon="award" />
        <Txt v="h1">The whole 90-day journey</Txt>
        <Txt soft>Part 1 (Days 1 to 14) is free. The pass unlocks every class, full AI marking and all practice.</Txt>
      </Stack>
      {loading ? <Loading /> : error ? <ErrorView error={error} onRetry={reload} /> : (
        <>
          <Stack gap={10}>
            {passes.map((p) => (
              <Pressable key={p.id} onPress={() => setSelected(p.id)}>
                <Card tone={pick === p.id ? 'primary' : 'default'} style={{ borderWidth: 2, borderColor: pick === p.id ? c.primary : c.line }}>
                  <Row style={{ justifyContent: 'space-between' }}>
                    <View style={{ flex: 1, gap: 2 }}>
                      <Txt v="title">{p.name}</Txt>
                      <Txt v="small" soft>{p.description}</Txt>
                    </View>
                    <Txt v="h2">৳{p.price_bdt}</Txt>
                  </Row>
                </Card>
              </Pressable>
            ))}
          </Stack>
          <Row gap={8}>
            <Chip label="bKash" selected={gateway === 'bkash'} onPress={() => setGateway('bkash')} />
            <Chip label="Nagad" selected={gateway === 'nagad'} onPress={() => setGateway('nagad')} />
          </Row>
          {data?.sandbox_mode ? (
            <Card tone="accent" style={{ gap: 8 }}>
              <Txt v="title">Test mode</Txt>
              <Txt soft>No real money moves. This activates a test pass so you can try everything.</Txt>
              <Button label="Activate test pass" loading={busy} onPress={paySandbox} />
            </Card>
          ) : (
            <Card style={{ gap: 12 }}>
              <Txt v="title">Pay with {gateway === 'bkash' ? 'bKash' : 'Nagad'}</Txt>
              <Txt soft>Send the amount to {number ? <Txt style={{ fontFamily: 'Inter_700Bold' }}>{number}</Txt> : 'our number'}, then paste the transaction ID. We activate your pass after a quick check. Nothing unlocks from the ID alone.</Txt>
              <Input label="Transaction ID" value={trx} onChangeText={setTrx} autoCapitalize="characters" placeholder="e.g. 9A3K2L1MZ" />
              <Button label="Submit for review" disabled={trx.trim().length < 8} loading={busy} onPress={submitTrx} />
            </Card>
          )}
          {!hasAccount ? <Txt v="small" faint>Tip: create a free account first so your pass follows you to the website and to a new phone.</Txt> : null}
          {message ? <Card tone="success"><Txt>{message}</Txt></Card> : null}
          {err ? <ErrorView error={err} /> : null}
          <Button label="Back to my journey" variant="ghost" onPress={() => router.back()} />
        </>
      )}
    </Screen>
  );
}
