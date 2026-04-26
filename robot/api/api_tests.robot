*** Settings ***
Documentation     REST API tests using Robot Framework + RequestsLibrary.
...               Targets JSONPlaceholder — a free fake REST API.
Library           RequestsLibrary
Library           Collections
Library           String

Suite Setup       Create Session    api    https://jsonplaceholder.typicode.com    verify=True
Suite Teardown    Delete All Sessions


*** Variables ***
${BASE_URL}       https://jsonplaceholder.typicode.com
${POST_ID}        1
${USER_ID}        1


*** Test Cases ***

GET All Posts Returns 200
    [Documentation]    Verify the /posts endpoint returns HTTP 200.
    [Tags]    smoke    api    get
    ${response}=    GET On Session    api    /posts
    Should Be Equal As Integers    ${response.status_code}    200

GET All Posts Returns 100 Items
    [Documentation]    The fake API always returns exactly 100 posts.
    [Tags]    api    get
    ${response}=    GET On Session    api    /posts
    ${posts}=    Set Variable    ${response.json()}
    Length Should Be    ${posts}    100

GET Single Post Returns Correct ID
    [Documentation]    Fetching /posts/1 should return a post with id=1.
    [Tags]    smoke    api    get
    ${response}=    GET On Session    api    /posts/${POST_ID}
    ${body}=    Set Variable    ${response.json()}
    Should Be Equal As Integers    ${body}[id]    ${POST_ID}

GET Single Post Has Required Fields
    [Documentation]    Verify response schema: id, title, body, userId must exist.
    [Tags]    api    schema
    ${response}=    GET On Session    api    /posts/${POST_ID}
    ${body}=    Set Variable    ${response.json()}
    Dictionary Should Contain Key    ${body}    id
    Dictionary Should Contain Key    ${body}    title
    Dictionary Should Contain Key    ${body}    body
    Dictionary Should Contain Key    ${body}    userId

GET Nonexistent Post Returns 404
    [Documentation]    Requesting a post that does not exist must return 404.
    [Tags]    api    negative
    ${response}=    GET On Session    api    /posts/99999    expected_status=404
    Should Be Equal As Integers    ${response.status_code}    404

POST Create New Post Returns 201
    [Documentation]    Creating a new resource should return HTTP 201.
    [Tags]    api    post
    &{payload}=    Create Dictionary    title=Robot Test    body=Created by RF    userId=${USER_ID}
    ${response}=    POST On Session    api    /posts    json=${payload}
    Should Be Equal As Integers    ${response.status_code}    201

POST Response Contains Assigned ID
    [Documentation]    The created resource response must include an integer id.
    [Tags]    api    post
    &{payload}=    Create Dictionary    title=Robot Test    body=Created by RF    userId=${USER_ID}
    ${response}=    POST On Session    api    /posts    json=${payload}
    ${body}=    Set Variable    ${response.json()}
    Dictionary Should Contain Key    ${body}    id
    Should Be True    isinstance(${body}[id], int)

PUT Update Post Returns 200
    [Documentation]    Full update of a post should return 200 with updated data.
    [Tags]    api    put
    &{payload}=    Create Dictionary    id=${POST_ID}    title=Updated by RF    body=New body    userId=${USER_ID}
    ${response}=    PUT On Session    api    /posts/${POST_ID}    json=${payload}
    Should Be Equal As Integers    ${response.status_code}    200
    ${body}=    Set Variable    ${response.json()}
    Should Be Equal    ${body}[title]    Updated by RF

PATCH Partial Update Returns 200
    [Documentation]    Partial update should return 200 with patched field.
    [Tags]    api    patch
    &{payload}=    Create Dictionary    title=Patched Title
    ${response}=    PATCH On Session    api    /posts/${POST_ID}    json=${payload}
    Should Be Equal As Integers    ${response.status_code}    200
    ${body}=    Set Variable    ${response.json()}
    Should Be Equal    ${body}[title]    Patched Title

DELETE Post Returns 200
    [Documentation]    Deleting a post should return 200 with an empty body.
    [Tags]    api    delete
    ${response}=    DELETE On Session    api    /posts/${POST_ID}
    Should Be Equal As Integers    ${response.status_code}    200

GET Users Returns 10 Items
    [Documentation]    The /users endpoint should return exactly 10 users.
    [Tags]    api    get
    ${response}=    GET On Session    api    /users
    Length Should Be    ${response.json()}    10

GET Comments For Post
    [Documentation]    Nested resource: /posts/1/comments should return comments with postId=1.
    [Tags]    api    get    nested
    ${response}=    GET On Session    api    /posts/${POST_ID}/comments
    Should Be Equal As Integers    ${response.status_code}    200
    ${comments}=    Set Variable    ${response.json()}
    Should Be True    len(${comments}) > 0

Filter Posts By UserId
    [Documentation]    Query parameter userId=1 should return only posts by user 1.
    [Tags]    api    filter
    &{params}=    Create Dictionary    userId=1
    ${response}=    GET On Session    api    /posts    params=${params}
    ${posts}=    Set Variable    ${response.json()}
    FOR    ${post}    IN    @{posts}
        Should Be Equal As Integers    ${post}[userId]    1
    END


*** Keywords ***

Response Should Have Status
    [Arguments]    ${response}    ${expected_status}
    Should Be Equal As Integers    ${response.status_code}    ${expected_status}
