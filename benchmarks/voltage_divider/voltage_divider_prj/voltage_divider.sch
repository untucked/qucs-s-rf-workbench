<Qucs Schematic 26.2.0>
<Properties>
  <View=-40,-80,1330,780,0.8,0,0>
  <Grid=10,10,1>
  <DataSet=voltage_divider.dat>
  <DataDisplay=voltage_divider.dpl>
  <OpenDisplay=0>
  <Script=voltage_divider.m>
  <RunScript=0>
  <showFrame=0>
</Properties>
<Symbol>
</Symbol>
<Components>
  <Vdc V1 1 60 140 15 -26 0 1 "10 V" 1>
  <R R1 1 160 110 -26 16 0 0 "1000 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <R R2 1 260 160 15 -26 0 1 "1000 Ohm" 1 "26.85" 0 "0" 0 "0" 0 "26.85" 0 "european" 0>
  <GND * 1 60 170 0 0 0 0>
  <GND * 1 260 190 0 0 0 0>
  <.DC DC1 1 60 280 0 36 0 0 "26.85" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "no" 0 "150" 0 "no" 0 "none" 0 "CroutLU" 0>
</Components>
<Wires>
  <60 110 130 110 "vin" 70 86 0 "">
  <190 110 260 110 "vout" 200 86 0 "">
  <260 110 260 130 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
