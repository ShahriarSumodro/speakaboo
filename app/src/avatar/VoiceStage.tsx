import React, { useEffect, useState } from 'react';
import { View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Director } from './performance';
import { Txt } from '../ui';

/** For characters that have no animation yet: a calm portrait whose halo pulses with their voice. */
export function VoiceStage({ director, name }: { director: Director; name: string }) {
  const [mouth, setMouth] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setMouth(director.frame(Date.now()).mouth), 50);
    return () => clearInterval(id);
  }, [director]);
  return (
    <LinearGradient colors={['#2B2230', '#3A2F55']} style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
      <View style={{ width: 170 + mouth * 40, height: 170 + mouth * 40, borderRadius: 120, backgroundColor: `rgba(124,107,255,${0.18 + mouth * 0.25})`, alignItems: 'center', justifyContent: 'center' }}>
        <View style={{ width: 140, height: 140, borderRadius: 70, backgroundColor: '#7C6BFF', alignItems: 'center', justifyContent: 'center' }}>
          <Txt style={{ fontSize: 56, lineHeight: 64 }} color="#fff">{name.replace(/^(Dr\.|Professor|Coach|Examiner)\s+/i, '').slice(0, 1).toUpperCase()}</Txt>
        </View>
      </View>
    </LinearGradient>
  );
}
