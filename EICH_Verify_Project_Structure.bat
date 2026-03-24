@echo off
echo ==========================================
echo   EICH SYSTEM STRUCTURE VERIFICATION
echo ==========================================
echo.

set ROOT=%cd%

echo Project Root:
echo %ROOT%
echo.

echo Checking folders...
echo -------------------------------

if exist src echo [OK] src
if not exist src echo [MISSING] src

if exist src\api echo [OK] src\api
if not exist src\api echo [MISSING] src\api

if exist src\ai_engine echo [OK] src\ai_engine
if not exist src\ai_engine echo [MISSING] src\ai_engine

if exist src\scoring_engine echo [OK] src\scoring_engine
if not exist src\scoring_engine echo [MISSING] src\scoring_engine

if exist src\reporting_engine echo [OK] src\reporting_engine
if not exist src\reporting_engine echo [MISSING] src\reporting_engine

if exist src\validation echo [OK] src\validation
if not exist src\validation echo [MISSING] src\validation

if exist src\utils echo [OK] src\utils
if not exist src\utils echo [MISSING] src\utils

if exist src\main echo [OK] src\main
if not exist src\main echo [MISSING] src\main

if exist templates echo [OK] templates
if not exist templates echo [MISSING] templates

if exist data echo [OK] data
if not exist data echo [MISSING] data

if exist data\schemas echo [OK] data\schemas
if not exist data\schemas echo [MISSING] data\schemas

if exist data\cache echo [OK] data\cache
if not exist data\cache echo [MISSING] data\cache

if exist reports echo [OK] reports
if not exist reports echo [MISSING] reports

if exist reports\generated_reports echo [OK] reports\generated_reports
if not exist reports\generated_reports echo [MISSING] reports\generated_reports

echo.
echo Checking Python modules...
echo -------------------------------

if exist src\api\api_server.py echo [OK] api_server.py
if not exist src\api\api_server.py echo [MISSING] api_server.py

if exist src\main\eich_main.py echo [OK] eich_main.py
if not exist src\main\eich_main.py echo [MISSING] eich_main.py

if exist src\ai_engine\ai_identifier.py echo [OK] ai_identifier.py
if not exist src\ai_engine\ai_identifier.py echo [MISSING] ai_identifier.py

if exist src\ai_engine\entity_disambiguator.py echo [OK] entity_disambiguator.py
if not exist src\ai_engine\entity_disambiguator.py echo [MISSING] entity_disambiguator.py

if exist src\ai_engine\ai_extractor.py echo [OK] ai_extractor.py
if not exist src\ai_engine\ai_extractor.py echo [MISSING] ai_extractor.py

if exist src\ai_engine\json_repair.py echo [OK] json_repair.py
if not exist src\ai_engine\json_repair.py echo [MISSING] json_repair.py

if exist src\ai_engine\cache_manager.py echo [OK] cache_manager.py
if not exist src\ai_engine\cache_manager.py echo [MISSING] cache_manager.py

if exist src\scoring_engine\eich_scoring_engine.py echo [OK] eich_scoring_engine.py
if not exist src\scoring_engine\eich_scoring_engine.py echo [MISSING] eich_scoring_engine.py

if exist src\reporting_engine\report_builder.py echo [OK] report_builder.py
if not exist src\reporting_engine\report_builder.py echo [MISSING] report_builder.py

if exist src\reporting_engine\dashboard_renderer.py echo [OK] dashboard_renderer.py
if not exist src\reporting_engine\dashboard_renderer.py echo [MISSING] dashboard_renderer.py

if exist src\validation\validator.py echo [OK] validator.py
if not exist src\validation\validator.py echo [MISSING] validator.py

if exist src\utils\institution_normalizer.py echo [OK] institution_normalizer.py
if not exist src\utils\institution_normalizer.py echo [MISSING] institution_normalizer.py

echo.
echo Checking schemas and template...
echo -------------------------------

if exist data\schemas\extraction_schema.json echo [OK] extraction_schema.json
if not exist data\schemas\extraction_schema.json echo [MISSING] extraction_schema.json

if exist data\schemas\reporting_schema.json echo [OK] reporting_schema.json
if not exist data\schemas\reporting_schema.json echo [MISSING] reporting_schema.json

if exist templates\EICH_template.html echo [OK] EICH_template.html
if not exist templates\EICH_template.html echo [MISSING] EICH_template.html

echo.
echo Checking configuration files...
echo -------------------------------

if exist requirements.txt echo [OK] requirements.txt
if not exist requirements.txt echo [MISSING] requirements.txt

echo.
echo ==========================================
echo   STRUCTURE VERIFICATION COMPLETE
echo ==========================================
echo.

pause