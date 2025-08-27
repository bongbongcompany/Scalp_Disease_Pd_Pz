import os

print("--- 'app' 폴더 구조를 확인합니다 ---")

# 현재 위치를 기준으로 'app' 폴더 경로를 설정합니다.
app_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app')

if not os.path.isdir(app_path):
    print(f"오류: 'app' 폴더를 찾을 수 없습니다. 현재 위치: {os.getcwd()}")
else:
    for root, dirs, files in os.walk(app_path):
        # 경로 깊이를 계산하여 들여쓰기를 만듭니다.
        level = root.replace(app_path, '').count(os.sep)
        indent = ' ' * 4 * level
        print(f'{indent}📂 {os.path.basename(root)}/')
        
        sub_indent = ' ' * 4 * (level + 1)
        for f in files:
            print(f'{sub_indent}📄 {f}')