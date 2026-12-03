import re

f = 'templates/index.html'
with open(f, 'r', encoding='utf-8') as file:
    content = file.read()

# Đoạn code để ẩn lỗi trong console
hide_code = """
<script>
// Ẩn các lỗi đỏ trong console
(function() {
    const originalError = console.error;
    const originalWarn = console.warn;
    
    // Ghi đè console.error và console.warn
    console.error = function(...args) {
        // Chỉ in ra nếu muốn debug (bỏ comment dòng dưới để bật lại)
        // originalError.apply(console, args);
    };
    
    console.warn = function(...args) {
        // Chỉ in ra nếu muốn debug
        // originalWarn.apply(console, args);
    };
})();
</script>
"""

# Chèn ngay trước thẻ </head>
if '</head>' in content:
    content = content.replace('</head>', hide_code + '</head>')
    print("✅ Đã thêm code ẩn lỗi vào file.")
else:
    print("❌ Không tìm thấy thẻ </head>. Kiểm tra file index.html.")

with open(f, 'w', encoding='utf-8') as file:
    file.write(content)

print("✅ Hoàn tất. Hãy làm mới trang (F5) để áp dụng.")
