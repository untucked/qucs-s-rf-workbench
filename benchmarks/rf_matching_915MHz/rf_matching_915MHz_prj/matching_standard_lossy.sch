<Qucs Schematic 26.2.0>
<Properties>
  <View=-40,-80,1330,780,0.8,0,0>
  <Grid=10,10,1>
  <DataSet=matching_standard_lossy.dat>
  <DataDisplay=matching_standard_lossy.dpl>
  <OpenDisplay=0>
  <Script=matching_standard_lossy.m>
  <RunScript=0>
  <showFrame=0>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Pac P1 1 50 130 15 -26 0 1 "1" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 50 160 0 0 0 0>
  <C C1 1 160 180 15 -26 0 1 "3.3 pF" 1 "" 0 "neutral" 0>
  <R R3 1 160 250 15 -26 0 1 "0.210836156 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <GND * 1 160 280 0 0 0 0>
  <L L1 1 260 100 -26 16 0 0 "10 nH" 1 "" 0>
  <R R2 1 360 100 -26 16 0 0 "1.27758101 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <R Rload 1 460 100 -26 16 0 0 "25 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <C Cload 1 560 100 -26 16 0 0 "5.79799428 pF" 1 "" 0 "neutral" 0>
  <GND * 1 620 100 0 0 0 0>
  <.SP SP1 1 60 380 0 61 0 0 "lin" 1 "800000000 Hz" 1 "1000000000 Hz" 1 "401" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>
  <Eqn Eqn1 1 330 393 -26 16 0 0 "S11_dB=dB(S[1,1])" 1 "yes" 0>
</Components>
<Wires>
  <50 100 160 100 "" 0 0 0 "">
  <160 100 160 150 "" 0 0 0 "">
  <160 210 160 220 "" 0 0 0 "">
  <160 100 230 100 "" 0 0 0 "">
  <290 100 330 100 "" 0 0 0 "">
  <390 100 430 100 "" 0 0 0 "">
  <490 100 530 100 "" 0 0 0 "">
  <590 100 620 100 "" 0 0 0 "">
</Wires>
<Diagrams>
  <Rect 740 320 380 240 3 #c0c0c0 1 00 1 0 1 1 0 -60 10 5 1 0 1 1 315 0 225 1 0 0 "" "" "">
  <"S11_dB" #005bcc 1 3 0 0 0>
  </Rect>
  <Smith 740 620 240 240 3 #c0c0c0 1 00 1 0 1 1 1 0 4 1 1 0 1 1 315 0 225 "" "" "">
  <"S[1,1]" #005bcc 0 3 0 0 0>
  </Smith>
</Diagrams>
<Paintings>
</Paintings>
