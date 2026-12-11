<Qucs Schematic 26.2.0>
<Properties>
  <View=-40,-80,1330,780,0.8,0,0>
  <Grid=10,10,1>
  <DataSet=lowpass_ideal.dat>
  <DataDisplay=lowpass_ideal.dpl>
  <OpenDisplay=0>
  <Script=lowpass_ideal.m>
  <RunScript=0>
  <showFrame=0>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Pac P1 1 40 130 15 -26 0 1 "1" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 40 160 0 0 0 0>
  <L L1 1 120 100 -26 16 0 0 "5.3750363 nH" 1 "" 0>
  <C C1 1 220 170 15 -26 0 1 "5.62881109 pF" 1 "" 0 "neutral" 0>
  <GND * 1 220 200 0 0 0 0>
  <L L2 1 300 100 -26 16 0 0 "17.3939829 nH" 1 "" 0>
  <C C2 1 400 170 15 -26 0 1 "5.62881109 pF" 1 "" 0 "neutral" 0>
  <GND * 1 400 200 0 0 0 0>
  <L L3 1 480 100 -26 16 0 0 "5.3750363 nH" 1 "" 0>
  <Pac P2 1 620 130 15 -26 0 1 "2" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 620 160 0 0 0 0>
  <.SP SP1 1 60 440 0 61 0 0 "lin" 1 "100000000 Hz" 1 "3000000000 Hz" 1 "581" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>
  <Eqn Eqn1 1 330 393 -26 16 0 0 "S11_dB=dB(S[1,1])" 1 "S21_dB=dB(S[2,1])" 1 "yes" 0>
</Components>
<Wires>
  <40 100 90 100 "" 0 0 0 "">
  <150 100 220 100 "" 0 0 0 "">
  <220 100 220 140 "" 0 0 0 "">
  <220 100 270 100 "" 0 0 0 "">
  <330 100 400 100 "" 0 0 0 "">
  <400 100 400 140 "" 0 0 0 "">
  <400 100 450 100 "" 0 0 0 "">
  <510 100 620 100 "" 0 0 0 "">
</Wires>
<Diagrams>
  <Rect 735 320 380 240 3 #c0c0c0 1 00 1 0 1 1 0 -60 10 5 1 0 1 1 315 0 225 1 0 0 "" "" "">
  <"S11_dB" #005bcc 1 3 0 0 0>
  <"S21_dB" #cb342b 1 3 0 0 0>
  </Rect>
  <Smith 735 620 240 240 3 #c0c0c0 1 00 1 0 1 1 1 0 4 1 1 0 1 1 315 0 225 "" "" "">
  <"S[1,1]" #005bcc 0 3 0 0 0>
  </Smith>
</Diagrams>
<Paintings>
</Paintings>
