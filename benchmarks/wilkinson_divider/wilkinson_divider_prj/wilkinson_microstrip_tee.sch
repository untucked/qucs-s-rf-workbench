<Qucs Schematic 26.2.0>
<Properties>
  <View=-40,-80,1330,780,0.8,0,0>
  <Grid=10,10,1>
  <DataSet=wilkinson_microstrip_tee.dat>
  <DataDisplay=wilkinson_microstrip_tee.dpl>
  <OpenDisplay=0>
  <Script=wilkinson_microstrip_tee.m>
  <RunScript=0>
  <showFrame=0>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Pac P1 1 50 180 15 -26 0 1 "1" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 50 210 0 0 0 0>
  <Pac P2 1 560 110 15 -26 0 1 "2" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 560 140 0 0 0 0>
  <Pac P3 1 560 250 15 -26 0 1 "3" 1 "50 Ohm" 1 "0 dBm" 0 "1 GHz" 0 "26.85" 0 "true" 0>
  <GND * 1 560 280 0 0 0 0>
  <SUBST Board 1 360 335 -26 16 0 0 "3.48" 1 "0.762 mm" 1 "0.035 mm" 1 "0.0037" 1 "1.72e-08" 1 "0" 1>
  <MTEE Tee 1 220 150 15 -26 0 3 "Board" 1 "0.900106638 mm" 1 "0.900106638 mm" 1 "1.30515462 mm" 1 "Hammerstad" 0 "Kirschning" 0 "26.85" 0 "showNumbers" 0>
  <MLIN Line1 1 330 80 -26 16 0 0 "Board" 1 "0.900106638 mm" 1 "19.041991 mm" 1 "Hammerstad" 0 "Kirschning" 0 "26.85" 0>
  <MLIN Line2 1 330 220 -26 16 0 0 "Board" 1 "0.900106638 mm" 1 "19.041991 mm" 1 "Hammerstad" 0 "Kirschning" 0 "26.85" 0>
  <R R1 1 460 150 15 -26 0 1 "100 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <.SP SP1 1 60 370 0 61 0 0 "lin" 1 "1800000000 Hz" 1 "3100000000 Hz" 1 "521" 1 "no" 0 "1" 0 "2" 0 "no" 0 "no" 0>
  <Eqn Eqn1 1 330 393 -26 16 0 0 "S11_dB=dB(S[1,1])" 1 "S21_dB=dB(S[2,1])" 1 "S31_dB=dB(S[3,1])" 1 "yes" 0>
</Components>
<Wires>
  <50 150 190 150 "" 0 0 0 "">
  <220 80 220 120 "" 0 0 0 "">
  <220 180 220 220 "" 0 0 0 "">
  <220 80 300 80 "" 0 0 0 "">
  <360 80 460 80 "" 0 0 0 "">
  <460 80 560 80 "" 0 0 0 "">
  <220 220 300 220 "" 0 0 0 "">
  <360 220 460 220 "" 0 0 0 "">
  <460 220 560 220 "" 0 0 0 "">
  <460 80 460 120 "" 0 0 0 "">
  <460 180 460 220 "" 0 0 0 "">
</Wires>
<Diagrams>
  <Rect 730 320 380 240 3 #c0c0c0 1 00 1 0 1 1 0 -60 10 5 1 0 1 1 315 0 225 1 0 0 "" "" "">
  <"S11_dB" #005bcc 1 3 0 0 0>
  <"S21_dB" #cb342b 1 3 0 0 0>
  <"S31_dB" #0c7f57 1 3 0 0 0>
  </Rect>
  <Smith 730 620 240 240 3 #c0c0c0 1 00 1 0 1 1 1 0 4 1 1 0 1 1 315 0 225 "" "" "">
  <"S[1,1]" #005bcc 0 3 0 0 0>
  </Smith>
</Diagrams>
<Paintings>
</Paintings>
