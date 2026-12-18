"""Original fictional evidence. These are source documents, never precomputed findings."""
DEMO = [
('01_dispatch_log.txt','Port dispatch recorder', '''ASTER-9 / DISPATCH RECORD
Source: Port dispatch recorder
Incident date: 2025-11-06

The Aster-9 convoy departed at 21:14 on 2025-11-06 from North Gate.
The Aster-9 convoy carried 6 sealed crates.
Mara Voss was at North Gate at 21:14 on 2025-11-06.
The perimeter camera was operational.
The dispatch entry was transcribed from the duty console after the incident.
'''),
('02_gate_witness.txt','Mara Voss', '''NORTH GATE / WITNESS STATEMENT
Source: Mara Voss
Incident date: 2025-11-06

The Aster-9 convoy departed at 21:14 on 2025-11-06 from North Gate.
The Aster-9 convoy carried 6 sealed crates.
The crates were sealed.
I observed the vehicle under the north floodlight, but did not inspect its cargo.
'''),
('03_wire_digest.txt','Mara Voss', '''HARBOR WIRE / EVENING DIGEST
Source: Mara Voss
Incident date: 2025-11-06

The Aster-9 convoy departed at 21:14 on 2025-11-06 from North Gate.
The Aster-9 convoy carried 6 sealed crates.
The account was relayed by the same gate witness quoted in the earlier statement.
'''),
('04_security_memo.txt','Security desk B', '''SECURITY DESK / SUPPLEMENTAL MEMORANDUM
Source: Security desk B
Incident date: 2025-11-06

The Aster-9 convoy departed at 22:40 on 2025-11-06 from South Gate.
The Aster-9 convoy carried 9 sealed crates.
The perimeter camera was offline.
The desk did not retain the original radio recording.
'''),
('05_route_plan.txt','Logistics planning office', '''LOGISTICS / ROUTE PLAN REVISION 3
Source: Logistics planning office
Incident date: 2025-11-06

The Aster-9 convoy was scheduled to depart at 20:50 on 2025-11-06 from North Gate.
Mara Voss was at South Gate at 19:10 on 2025-11-06.
The Aster-9 convoy carried approximately 7 sealed crates according to an early estimate.
This plan records intended movements rather than a verified departure.
'''),
('06_receiving_register.txt','East Annex receiving clerk', '''EAST ANNEX / RECEIVING REGISTER
Source: East Annex receiving clerk
Incident date: 2025-11-06

The Aster-9 convoy arrived at 23:08 on 2025-11-06 at East Annex.
The receiving bay was open.
The unloading team reported that the seals needed manual inspection.
'''),
]
