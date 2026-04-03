# Frontend Validation Audit

## Summary
- total_tested: 70
- verified: 60
- invalid_format: 0
- institute_not_found: 10
- city_mismatch: 0
- city_unresolved: 0
- verification_unavailable: 0

## Comparison
- verified: before=6 after=60
- invalid_format: before=4 after=0
- institute_not_found: before=1 after=10
- city_mismatch: before=6 after=0
- city_unresolved: before=0 after=0
- verification_unavailable: before=53 after=0

## Changed Fail To Pass (54)
- Row 3: Madras Christian College | Chennai | city_mismatch -> verified
- Row 5: Presidency College | Chennai | city_mismatch -> verified
- Row 8: SRM Institute of Science and Technology | Chennai | city_mismatch -> verified
- Row 12: Maharaja's College, Ernakulam | Cochin | invalid_format -> verified
- Row 13: Sacred Heart College, Thevara | Cochin | invalid_format -> verified
- Row 14: St. Teresa's College, Ernakulam | Cochin | invalid_format -> verified
- Row 15: St. Albert's College, Ernakulam | Cochin | invalid_format -> verified
- Row 16: Rajagiri College of Social Sciences | Cochin | city_mismatch -> verified
- Row 18: Cochin University of Science and Technology | Cochin | city_mismatch -> verified
- Row 19: SCMS School of Engineering and Technology | Cochin | verification_unavailable -> verified
- Row 20: Federal Institute of Science and Technology | Cochin | verification_unavailable -> verified
- Row 21: Toc H Institute of Science and Technology | Cochin | verification_unavailable -> verified
- Row 22: St. Joseph's College | Bengaluru | verification_unavailable -> verified
- Row 23: Christ University | Bengaluru | verification_unavailable -> verified
- Row 24: Mount Carmel College | Bengaluru | verification_unavailable -> verified
- Row 25: Jain University | Bengaluru | verification_unavailable -> verified
- Row 26: St. Joseph's University | Bengaluru | verification_unavailable -> verified
- Row 28: PES University | Bengaluru | verification_unavailable -> verified
- Row 29: BMS College of Engineering | Bengaluru | verification_unavailable -> verified
- Row 30: M.S. Ramaiah Institute of Technology | Bengaluru | verification_unavailable -> verified
- Row 31: Bangalore University | Bengaluru | verification_unavailable -> verified
- Row 32: Sri Venkateswara College | Delhi | verification_unavailable -> verified
- Row 33: Lady Shri Ram College for Women | Delhi | verification_unavailable -> verified
- Row 34: Hansraj College | Delhi | verification_unavailable -> verified
- Row 35: Jesus and Mary College | Delhi | verification_unavailable -> verified
- Row 36: St. Stephen's College | Delhi | verification_unavailable -> verified
- Row 37: Miranda House | Delhi | verification_unavailable -> verified
- Row 38: Hindu College | Delhi | verification_unavailable -> verified
- Row 39: Ramjas College | Delhi | verification_unavailable -> verified
- Row 40: Gargi College | Delhi | verification_unavailable -> verified
- Row 41: Delhi Technological University | Delhi | verification_unavailable -> verified
- Row 42: St. Xavier's College | Mumbai | verification_unavailable -> verified
- Row 43: H.R. College of Commerce and Economics | Mumbai | verification_unavailable -> verified
- Row 44: Jai Hind College | Mumbai | verification_unavailable -> verified
- Row 45: K.C. College | Mumbai | verification_unavailable -> verified
- Row 46: Mithibai College | Mumbai | verification_unavailable -> verified
- Row 48: University of Mumbai | Mumbai | verification_unavailable -> verified
- Row 49: Indian Institute of Technology Bombay | Mumbai | verification_unavailable -> verified
- Row 50: Dwarkadas J. Sanghvi College of Engineering | Mumbai | verification_unavailable -> verified
- Row 52: Osmania University | Hyderabad | verification_unavailable -> verified
- Row 53: St. Francis College for Women | Hyderabad | verification_unavailable -> verified
- Row 54: Nizam College | Hyderabad | verification_unavailable -> verified
- Row 56: University of Hyderabad | Hyderabad | verification_unavailable -> verified
- Row 57: Jawaharlal Nehru Technological University Hyderabad | Hyderabad | verification_unavailable -> verified
- Row 59: Vasavi College of Engineering | Hyderabad | verification_unavailable -> verified
- Row 60: St. Ann's College for Women | Hyderabad | verification_unavailable -> verified
- Row 62: St. Xavier's College | Kolkata | verification_unavailable -> verified
- Row 63: Scottish Church College | Kolkata | verification_unavailable -> verified
- Row 64: Presidency University | Kolkata | verification_unavailable -> verified
- Row 65: Jadavpur University | Kolkata | verification_unavailable -> verified
- Row 66: University of Calcutta | Kolkata | verification_unavailable -> verified
- Row 67: Lady Brabourne College | Kolkata | verification_unavailable -> verified
- Row 68: Asutosh College | Kolkata | verification_unavailable -> verified
- Row 69: Loreto College | Kolkata | verification_unavailable -> verified

## Failed Rows (10)
- Row 6: Women's Christian College | Chennai | institute_not_found | matched_city=None | confidence=0.72 | Scan cannot be performed because this institute could not be verified.
- Row 17: Rajagiri School of Engineering and Technology | Cochin | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 27: RV College of Engineering | Bengaluru | institute_not_found | matched_city=None | confidence=0.805 | Scan cannot be performed because this institute could not be verified.
- Row 47: NMIMS University | Mumbai | institute_not_found | matched_city=None | confidence=0.414 | Scan cannot be performed because this institute could not be verified.
- Row 51: K.J. Somaiya College of Engineering | Mumbai | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 55: Loyola Academy Degree and PG College | Hyderabad | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 58: Chaitanya Bharathi Institute of Technology | Hyderabad | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 61: Badruka College of Commerce and Arts | Hyderabad | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 70: Goenka College of Commerce and Business Administration | Kolkata | institute_not_found | matched_city=None | confidence=0.0 | Scan cannot be performed because this institute could not be verified.
- Row 71: Maulana Azad College | Kolkata | institute_not_found | matched_city=None | confidence=0.595 | Scan cannot be performed because this institute could not be verified.