*** Settings ***
Documentation     RPA workflow automation using Robot Framework.
...               Demonstrates a business process: read a CSV, process orders,
...               generate a summary report — the kind of task an RPA bot handles daily.
Library           OperatingSystem
Library           Collections
Library           String
Library           DateTime
Library           ${CURDIR}/../../src/rpa_library/OrderLibrary.py


*** Variables ***
${DATA_DIR}       ${CURDIR}/../../data
${REPORTS_DIR}    ${CURDIR}/../../reports
${INPUT_FILE}     ${DATA_DIR}/sample_orders.csv
${OUTPUT_JSON}    ${REPORTS_DIR}/rpa_order_summary.json
${OUTPUT_CSV}     ${REPORTS_DIR}/rpa_processed_orders.csv


*** Test Cases ***

Process Order Workflow - Smoke Test
    [Documentation]    Full end-to-end order processing RPA workflow.
    [Tags]    rpa    smoke    workflow
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    Should Be True    len(${orders}) > 0    No orders were loaded
    ${processed}=    Process Orders    ${orders}
    ${summary}=    Build Summary    ${processed}
    Export Summary To JSON    ${summary}    ${OUTPUT_JSON}
    File Should Exist    ${OUTPUT_JSON}
    Log    Workflow completed: ${summary}[total_orders] orders processed.

Validate All Orders Have Required Fields
    [Documentation]    Each row in the CSV must have order_id, product, qty, price, status.
    [Tags]    rpa    validation
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    FOR    ${order}    IN    @{orders}
        Dictionary Should Contain Key    ${order}    order_id
        Dictionary Should Contain Key    ${order}    product
        Dictionary Should Contain Key    ${order}    qty
        Dictionary Should Contain Key    ${order}    price
        Dictionary Should Contain Key    ${order}    status
    END

Filter Pending Orders Only
    [Documentation]    After processing, only pending orders should be flagged for action.
    [Tags]    rpa    filter
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    ${processed}=    Process Orders    ${orders}
    ${pending}=    Filter By Status    ${processed}    pending
    FOR    ${order}    IN    @{pending}
        Should Be Equal    ${order}[status]    pending
    END

Anomaly Detection Flags High Value Orders
    [Documentation]    Orders with total value > 500 must be flagged as anomalies.
    [Tags]    rpa    anomaly
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    ${processed}=    Process Orders    ${orders}
    ${anomalies}=    Get Anomalies    ${processed}
    Log    Found ${anomalies.__len__()} anomalies
    FOR    ${order}    IN    @{anomalies}
        Should Be True    ${order}[total_value] > 500
    END

Export Processed Orders To CSV
    [Documentation]    Processed output CSV must exist and have enriched columns.
    [Tags]    rpa    export
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    ${processed}=    Process Orders    ${orders}
    Export To CSV    ${processed}    ${OUTPUT_CSV}
    File Should Exist    ${OUTPUT_CSV}
    ${content}=    Get File    ${OUTPUT_CSV}
    Should Contain    ${content}    total_value
    Should Contain    ${content}    is_anomaly
    Should Contain    ${content}    processed_at

Summary Report Has Correct Structure
    [Documentation]    The JSON summary report must contain all expected keys.
    [Tags]    rpa    report
    Setup Data Directory
    Create Sample Orders CSV    ${INPUT_FILE}
    ${orders}=    Read Orders From CSV    ${INPUT_FILE}
    ${processed}=    Process Orders    ${orders}
    ${summary}=    Build Summary    ${processed}
    Dictionary Should Contain Key    ${summary}    total_orders
    Dictionary Should Contain Key    ${summary}    pending_count
    Dictionary Should Contain Key    ${summary}    anomaly_count
    Dictionary Should Contain Key    ${summary}    pending_total_value


*** Keywords ***

Setup Data Directory
    [Documentation]    Ensure data and reports directories exist.
    Create Directory    ${DATA_DIR}
    Create Directory    ${REPORTS_DIR}
