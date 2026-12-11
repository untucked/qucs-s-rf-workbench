<Qucs Schematic 26.2.0>
<Properties>
  <View=-40,-80,1330,780,0.8,0,0>
  <Grid=10,10,1>
  <DataSet=coplanar_line.dat>
  <DataDisplay=coplanar_line.dpl>
  <OpenDisplay=0>
  <Script=coplanar_line.m>
  <RunScript=0>
  <showFrame=0>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Pac P1 1 50 130 15 -26 0 1 "1" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 50 160 0 0 0 0>
  <Pac P2 1 460 130 15 -26 0 1 "2" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 460 160 0 0 0 0>
  <CLIN Line1 1 250 100 -26 16 0 0 "Board" 1 "1.65 mm" 1 "0.22 mm" 1 "16 mm" 1 "Metal" 0 "yes" 0>
  <SUBST Board 1 400 250 -26 16 0 0 "3.48" 1 "0.762 mm" 1 "0.035 mm" 1 "0.0037" 1 "1.72e-8" 1 "0" 1>
  <.SP SP1 1 60 380 0 61 0 0 "lin" 1 "1000000000 Hz" 1 "4000000000 Hz" 1 "601" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>
  <Eqn Eqn1 1 330 393 -26 16 0 0 "S11_dB=dB(S[1,1])" 1 "S21_dB=dB(S[2,1])" 1 "yes" 0>
</Components>
<Wires>
  <50 100 220 100 "" 0 0 0 "">
  <280 100 460 100 "" 0 0 0 "">
</Wires>
<Diagrams>
  <Rect 600 320 380 240 3 #c0c0c0 1 00 1 0 1 1 0 -60 10 5 1 0 1 1 315 0 225 1 0 0 "" "" "">
  <"S11_dB" #005bcc 1 3 0 0 0>
  <"S21_dB" #cb342b 1 3 0 0 0>
  </Rect>
  <Smith 600 620 240 240 3 #c0c0c0 1 00 1 0 1 1 1 0 4 1 1 0 1 1 315 0 225 "" "" "">
  <"S[1,1]" #005bcc 0 3 0 0 0>
  </Smith>
</Diagrams>
<Paintings>
</Paintings>
