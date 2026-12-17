#!/bin/bash
# Ai assisted with polishing this smoke test
# Smoke-test the hbntory API with curl. Start it first with ./run.sh
#   ./smoke_test.sh                     prompts for the admin password
#   ADMIN_PASSWORD=... ./smoke_test.sh
#   BASE=http://host:8000 ./smoke_test.sh
# Needs two branches with stock rows (setup.py creates them). One stock value is
# changed during the run and restored at the end. It uses one fixed test user,
# 'smoke_user' (SMOKE_USER=name to change it): created on the first run, reset
# (first branch, active, new random password) on later runs, and left deactivated.

BASE=${BASE:-http://127.0.0.1:8000}
ADMIN_USER=${ADMIN_USERNAME:-admin}
if [ -z "$ADMIN_PASSWORD" ]; then
    read -rsp "Admin password: " ADMIN_PASSWORD
    echo
fi

tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
pass=0
fail=0

# check "description" expected_http_status curl-args...
check() {
    local desc=$1 want=$2 code
    shift 2
    code=$(curl -s -o "$tmp" -w '%{http_code}' "$@")
    if [ "$code" = "$want" ]; then
        pass=$((pass + 1)); printf 'PASS  %s (%s)\n' "$desc" "$code"
    else
        fail=$((fail + 1))
        printf 'FAIL  %s (wanted %s, got %s)\n      %s\n' "$desc" "$want" "$code" "$(cat "$tmp")"
    fi
}

json() { python3 -c "import sys,json;d=json.load(sys.stdin);print($1)" < "$tmp"; }

value() {
    local got
    got=$(json "$3")
    if [ "$got" = "$2" ]; then
        pass=$((pass + 1)); printf 'PASS  %s (%s)\n' "$1" "$got"
    else
        fail=$((fail + 1)); printf 'FAIL  %s (wanted %s, got %s)\n' "$1" "$2" "$got"
    fi
}

echo "== Auth =="
check "login with wrong password is rejected" 401 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$ADMIN_USER" --data-urlencode "password=wrong-password"
check "login with unknown user is rejected" 401 -X POST "$BASE/auth/login" \
    --data-urlencode "username=nobody_here" --data-urlencode "password=wrong-password"
check "request without a token is rejected" 401 "$BASE/me"
check "admin login" 200 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$ADMIN_USER" --data-urlencode "password=$ADMIN_PASSWORD"
TOKEN=$(json "d['access_token']" 2>/dev/null)
if [ -z "$TOKEN" ]; then
    echo "Cannot continue without an admin token."
    exit 1
fi
A=(-H "Authorization: Bearer $TOKEN")
JSON=(-H "Content-Type: application/json")
check "GET /me" 200 "${A[@]}" "$BASE/me"
value "  role is admin" admin "d['role']"
ADMIN_ID=$(json "d['id']")

echo; echo "== Branches and stock (admin) =="
check "GET /branches" 200 "${A[@]}" "$BASE/branches"
BR1=$(json "d[0]['id']" 2>/dev/null)
BR2=$(json "d[1]['id']" 2>/dev/null)
if [ -z "$BR1" ] || [ -z "$BR2" ]; then
    echo "Need at least two branches. Run: python3 setup.py"
    exit 1
fi
check "GET /branches/$BR1/stock" 200 "${A[@]}" "$BASE/branches/$BR1/stock"
ITEM1=$(json "d[0]['id']" 2>/dev/null)
if [ -z "$ITEM1" ]; then
    echo "Branch $BR1 has no stock rows. Run: python3 setup.py"
    exit 1
fi
ORIG=$(json "d[0]['stock']")
PROD1=$(json "d[0]['prod_id']")
check "GET /branches/$BR2/stock" 200 "${A[@]}" "$BASE/branches/$BR2/stock"
ITEM2=$(json "d[0]['id']" 2>/dev/null)
if [ -z "$ITEM2" ]; then
    echo "Branch $BR2 has no stock rows. Run: python3 setup.py"
    exit 1
fi
check "stock for an unknown branch is 404" 404 "${A[@]}" "$BASE/branches/99999/stock"
check "GET /products/$PROD1/stock (across branches)" 200 "${A[@]}" "$BASE/products/$PROD1/stock"

echo; echo "== Changing stock =="
check "PUT /stock/$ITEM1 set to 50" 200 -X PUT "${A[@]}" "${JSON[@]}" "$BASE/stock/$ITEM1" \
    -d '{"stock": 50}'
value "  stock is 50" 50 "d['stock']"
check "POST adjust +5" 200 -X POST "${A[@]}" "${JSON[@]}" "$BASE/stock/$ITEM1/adjust" \
    -d '{"delta": 5}'
value "  stock is 55" 55 "d['stock']"
check "POST adjust below zero is refused" 400 -X POST "${A[@]}" "${JSON[@]}" \
    "$BASE/stock/$ITEM1/adjust" -d '{"delta": -1000}'
check "PUT negative stock is refused" 422 -X PUT "${A[@]}" "${JSON[@]}" "$BASE/stock/$ITEM1" \
    -d '{"stock": -1}'
check "adjust on a missing item" 404 -X POST "${A[@]}" "${JSON[@]}" "$BASE/stock/999999/adjust" \
    -d '{"delta": 1}'

echo; echo "== Creating users (admin) =="
NAME=${SMOKE_USER:-smoke_user}
PW=$(python3 -c "import secrets;print(secrets.token_urlsafe(12))")
check "GET /users (look for $NAME)" 200 "${A[@]}" "$BASE/users"
NEW_ID=$(json "next((u['id'] for u in d if u['name']=='$NAME'), '')")
check "common user without a branch is refused" 422 -X POST "${A[@]}" "${JSON[@]}" "$BASE/users" \
    -d "{\"name\":\"$NAME\",\"password\":\"$PW\"}"
check "unknown branch is refused" 422 -X POST "${A[@]}" "${JSON[@]}" "$BASE/users" \
    -d "{\"name\":\"$NAME\",\"password\":\"$PW\",\"branch_id\":99999}"
check "password too short is refused" 422 -X POST "${A[@]}" "${JSON[@]}" "$BASE/users" \
    -d "{\"name\":\"$NAME\",\"password\":\"short\",\"branch_id\":$BR1}"
if [ -z "$NEW_ID" ]; then
    check "create common user in the first branch" 201 -X POST "${A[@]}" "${JSON[@]}" "$BASE/users" \
        -d "{\"name\":\"$NAME\",\"password\":\"$PW\",\"branch_id\":$BR1}"
    NEW_ID=$(json "d['id']")
else
    check "reset existing $NAME (first branch, active, new password)" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
        "$BASE/users/$NEW_ID" -d "{\"status\":\"active\",\"branch_id\":$BR1,\"password\":\"$PW\"}"
fi
check "duplicate user is refused" 409 -X POST "${A[@]}" "${JSON[@]}" "$BASE/users" \
    -d "{\"name\":\"$NAME\",\"password\":\"$PW\",\"branch_id\":$BR1}"

echo; echo "== Branch scoping (as the new common user) =="
check "common user login" 200 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$NAME" --data-urlencode "password=$PW"
UTOKEN=$(json "d['access_token']" 2>/dev/null)
U=(-H "Authorization: Bearer $UTOKEN")
if [ -n "$UTOKEN" ]; then
    check "own branch stock" 200 "${U[@]}" "$BASE/branches/$BR1/stock"
    check "other branch stock is forbidden" 403 "${U[@]}" "$BASE/branches/$BR2/stock"
    check "cross-branch product view is forbidden" 403 "${U[@]}" "$BASE/products/$PROD1/stock"
    check "editing another branch's stock is forbidden" 403 -X PUT "${U[@]}" "${JSON[@]}" \
        "$BASE/stock/$ITEM2" -d '{"stock": 1}'
    check "creating users is admin only" 403 -X POST "${U[@]}" "${JSON[@]}" "$BASE/users" \
        -d "{\"name\":\"x_$NAME\",\"password\":\"$PW\",\"branch_id\":$BR1}"
    check "listing users is admin only" 403 "${U[@]}" "$BASE/users"
    check "updating users is admin only" 403 -X PATCH "${U[@]}" "${JSON[@]}" \
        "$BASE/users/$NEW_ID" -d '{"role":"admin","branch_id":null}'
fi

echo; echo "== Managing users (admin) =="
check "GET /users" 200 "${A[@]}" "$BASE/users"
value "  new user is listed" True "any(u['name']=='$NAME' for u in d)"
value "  password hashes are never returned" False "any('password_hash' in u for u in d)"
check "PATCH with nothing to change is refused" 422 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{}'
check "PATCH with an invalid status is refused" 422 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"status":"banned"}'
check "PATCH unknown user" 404 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/999999" -d '{"status":"inactive"}'
check "admin can't deactivate their own account" 400 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$ADMIN_ID" -d '{"status":"inactive"}'
check "admin role with a branch is refused" 422 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"role":"admin"}'
check "move user to the second branch" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d "{\"branch_id\":$BR2}"
value "  branch_id is the second branch" "$BR2" "d['branch_id']"
if [ -n "$UTOKEN" ]; then
    check "moved user can read the second branch" 200 "${U[@]}" "$BASE/branches/$BR2/stock"
    check "moved user can't read the first branch" 403 "${U[@]}" "$BASE/branches/$BR1/stock"
fi
check "PATCH with a too-short password is refused" 422 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"password":"short"}'
OLD_PW=$PW
PW=$(python3 -c "import secrets;print(secrets.token_urlsafe(12))")
check "admin resets the user's password" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d "{\"password\":\"$PW\"}"
value "  password hash is not returned" False "'password' in d or 'password_hash' in d"
check "old password no longer works" 401 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$NAME" --data-urlencode "password=$OLD_PW"
check "new password works" 200 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$NAME" --data-urlencode "password=$PW"
check "deactivate user" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"status":"inactive"}'
value "  status is inactive" inactive "d['status']"
if [ -n "$UTOKEN" ]; then
    check "deactivated user's existing token stops working" 401 "${U[@]}" "$BASE/me"
fi
check "deactivated user can't log in" 401 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$NAME" --data-urlencode "password=$PW"
check "reactivate user" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"status":"active"}'
check "reactivated user can log in again" 200 -X POST "$BASE/auth/login" \
    --data-urlencode "username=$NAME" --data-urlencode "password=$PW"
check "deactivate again (cleanup)" 200 -X PATCH "${A[@]}" "${JSON[@]}" \
    "$BASE/users/$NEW_ID" -d '{"status":"inactive"}'

echo; echo "== Cleanup =="
check "restore original stock ($ORIG)" 200 -X PUT "${A[@]}" "${JSON[@]}" "$BASE/stock/$ITEM1" \
    -d "{\"stock\": $ORIG}"

echo; echo "Passed: $pass   Failed: $fail"
[ "$fail" -eq 0 ]