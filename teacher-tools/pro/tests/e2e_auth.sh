#!/bin/bash
# Chạy khi app đang chạy ở cổng 3100: cd qr-exam-pro/apps/web && PORT=3100 pnpm start
# Đăng nhập bằng API của Auth.js rồi thử mở từng khu vực. In: vai trò → mã trạng thái từng khu vực.
B=http://localhost:3100
login() { # $1 email, $2 password, $3 cookie jar
  rm -f "$3"
  csrf=$(curl -s -c "$3" $B/api/auth/csrf | python3 -c 'import sys,json;print(json.load(sys.stdin)["csrfToken"])')
  curl -s -b "$3" -c "$3" -o /dev/null -w "%{redirect_url}" -X POST $B/api/auth/callback/credentials \
    --data-urlencode "csrfToken=$csrf" --data-urlencode "email=$1" --data-urlencode "password=$2"
}
for acc in admin@example.com rade@example.com gvcoithi01@example.com scan@example.com gvcham01@example.com 070001@hs.example.com; do
  jar=$(mktemp)
  r=$(login $acc matkhau123 $jar)
  home=$(curl -s -b $jar -o /dev/null -w "%{redirect_url}" $B/vi)
  line="$acc → ${home#$B}  |"
  for s in admin author proctor scan grading me s/abc a/abc/1; do
    code=$(curl -s -b $jar -o /dev/null -w "%{http_code}" $B/vi/$s)
    loc=$(curl -s -b $jar -o /dev/null -w "%{redirect_url}" $B/vi/$s)
    [ "$code" = 200 ] && mark=OK || mark="→${loc#$B/vi/}"
    line="$line $s:$mark"
  done
  echo "$line"
done
echo "sai mật khẩu → $(login admin@example.com sai $(mktemp))"
