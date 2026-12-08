import React from 'react';
import { Redirect } from 'expo-router';
import { View } from 'react-native';
import { useAuth } from '../src/auth';
import { Loading } from '../src/ui';

export default function Index() {
  const { status } = useAuth();
  if (status === 'loading') return <View style={{ flex: 1 }}><Loading /></View>;
  return <Redirect href={status === 'ready' ? '/(tabs)' : '/welcome'} />;
}
