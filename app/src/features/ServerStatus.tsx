import React, { useEffect, useState } from 'react';
import { View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { api, client } from '../api';
import { checkAi } from '../lib/serverStatus';
import { Txt } from '../ui';
import { radius, useTheme } from '../theme';

/** A thin banner shown only when something stops voice detection, marking or replies from working. */
export function ServerStatus() {
  const { c } = useTheme();
  const [msg, setMsg] = useState('');
  useEffect(() => {
    let live = true;
    api
      .health()
      .then((h) => live && setMsg(checkAi(h).problems[0] ?? ''))
      .catch(() => live && setMsg(`Cannot reach the Speakaboo server at ${client.baseUrl}. Start it, keep your phone on the same Wi-Fi, and allow port 8000 in the Windows firewall.`));
    return () => {
      live = false;
    };
  }, []);
  if (!msg) return null;
  return (
    <View style={{ margin: 12, marginBottom: 0, flexDirection: 'row', gap: 10, alignItems: 'flex-start', backgroundColor: c.dangerSoft, borderRadius: radius.md, padding: 12 }}>
      <Feather name="alert-triangle" size={18} color={c.danger} style={{ marginTop: 2 }} />
      <Txt v="small" color={c.danger} style={{ flex: 1, lineHeight: 19 }}>{msg}</Txt>
    </View>
  );
}
