# pip install scikit-learn matplotlib seaborn
# pip install tqdm

import time
import os
import copy
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torchvision import transforms
from torch.utils.data import Dataset, DataLoader
from efficientnet_pytorch import EfficientNet
import pandas as pd
from PIL import Image
from tqdm import tqdm
# <--- 1. 평가에 필요한 라이브러리들 가져오기
from sklearn.metrics import confusion_matrix, classification_report
import seaborn as sns
import matplotlib.pyplot as plt

# ====================================================================
# 1. 설정 (Configuration)
# ====================================================================
# GPU 사용 설정
device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {device}")

# 경로 및 하이퍼파라미터
data_train_path = './split_data/train'
data_test_path = './split_data/test'
metadata_path = './meta_edit.csv'
num_classes = 2
model_name = 'efficientnet-b1'
batch_size = 16
num_epochs = 50
patience = 5
metadata_dim = 5

# ====================================================================
# 2. 커스텀 데이터셋 (Simplified Custom Dataset)
# ====================================================================
class ScalpDataset(Dataset):
    def __init__(self, data_path, metadata_df, transform=None):
        self.transform = transform
        self.data_samples = []

        file_to_meta = {str(row['파일이름']): row for _, row in metadata_df.iterrows()}
        default_meta = [0.0] * metadata_dim
        expected_meta_cols = ['성별', '나이', '샴푸사용빈도', '펌주기', '염색주기']

        binary_class_map = {
            '01.none': 0,
            '02.Mild': 1,
            '03.Moderate': 1,
            '04.Severe': 1
        }

        class_names = os.listdir(data_path)

        for class_name in class_names:
            if class_name not in binary_class_map:
                continue

            label = binary_class_map[class_name]
            class_dir = os.path.join(data_path, class_name)
            if not os.path.isdir(class_dir):
                continue

            for file_name in os.listdir(class_dir):
                if file_name.lower().endswith(('.png', '.jpg', '.jpeg')):
                    img_path = os.path.join(class_dir, file_name)
                    file_name_key = file_name.split('.')[0]
                    meta_row = file_to_meta.get(file_name_key)

                    if meta_row is not None:
                        meta_features = [meta_row.get(col, 0.0) for col in expected_meta_cols]
                    else:
                        meta_features = default_meta

                    self.data_samples.append((img_path, meta_features, label))

        if not self.data_samples:
            raise ValueError(
                f"Dataset at path '{data_path}' is empty. Please check the folder names and contents."
            )
        print(f"Loaded {len(self.data_samples)} images from {data_path}")


    def __len__(self):
        return len(self.data_samples)

    def __getitem__(self, idx):
        img_path, meta_features, label = self.data_samples[idx]
        image = Image.open(img_path).convert('RGB')

        if self.transform:
            image = self.transform(image)

        meta_features = torch.tensor(meta_features, dtype=torch.float)
        return image, meta_features, label

# ====================================================================
# 3. 모델 정의 (Multi-input Model)
# ====================================================================
class MultiInputModel(nn.Module):
    def __init__(self, num_classes, metadata_dim):
        super(MultiInputModel, self).__init__()

        self.image_model = EfficientNet.from_pretrained(model_name)
        image_feature_dim = self.image_model._fc.in_features
        self.image_model._fc = nn.Identity()

        self.metadata_model = nn.Sequential(
            nn.Linear(metadata_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(64, 32),
            nn.ReLU()
        )

        self.classifier = nn.Sequential(
            nn.Dropout(p=0.5),
            nn.Linear(image_feature_dim + 32, num_classes)
        )

    def forward(self, image_input, metadata_input):
        image_features = self.image_model(image_input)
        metadata_features = self.metadata_model(metadata_input)
        combined_features = torch.cat((image_features, metadata_features), dim=1)
        output = self.classifier(combined_features)
        return output

# ====================================================================
# 4. 학습 및 평가 함수
# ====================================================================
def train_model(model, train_loader, test_loader, criterion, optimizer, scheduler, num_epochs, patience):
    since = time.time()
    best_acc = 0.0
    best_model_wts = copy.deepcopy(model.state_dict())
    epochs_no_improve = 0
    
    for epoch in range(num_epochs):
        print(f'Epoch {epoch+1}/{num_epochs}\n' + '-'*10)
        
        for phase in ['train', 'test']:
            if phase == 'train':
                model.train()
                dataloader = train_loader
            else:
                model.eval()
                dataloader = test_loader

            running_loss = 0.0
            running_corrects = 0
            
            dataloader_with_bar = tqdm(dataloader, desc=f"{phase.capitalize()} Phase", unit="batch")

            for inputs, metas, labels in dataloader_with_bar:
                inputs, metas, labels = inputs.to(device), metas.to(device), labels.to(device)
                optimizer.zero_grad()
                
                with torch.set_grad_enabled(phase == 'train'):
                    outputs = model(inputs, metas)
                    _, preds = torch.max(outputs, 1)
                    loss = criterion(outputs, labels)

                    if phase == 'train':
                        loss.backward()
                        optimizer.step()
                
                running_loss += loss.item() * inputs.size(0)
                running_corrects += torch.sum(preds == labels.data)

            epoch_loss = running_loss / len(dataloader.dataset)
            epoch_acc = running_corrects.double() / len(dataloader.dataset)

            print(f'\n{phase.capitalize()} Loss: {epoch_loss:.4f} Acc: {epoch_acc:.4f}')

            if phase == 'test':
                scheduler.step(epoch_loss)
                if epoch_acc > best_acc:
                    best_acc = epoch_acc
                    best_model_wts = copy.deepcopy(model.state_dict())
                    epochs_no_improve = 0
                else:
                    epochs_no_improve += 1
        
        if epochs_no_improve >= patience:
            print(f'\nEarly stopping triggered after {patience} epochs with no improvement.')
            break
        print()

    time_elapsed = time.time() - since
    print(f'Training complete in {time_elapsed // 60:.0f}m {time_elapsed % 60:.0f}s')
    print(f'Best Test Acc: {best_acc:.4f}')
    
    model.load_state_dict(best_model_wts)
    return model

# ====================================================================
# 5. 최종 평가 및 시각화 함수 (새로 추가!)
# ====================================================================
def evaluate_model(model, dataloader, device, class_names):
    print("\n--- Final Model Evaluation ---")
    model.eval()  # 모델을 평가 모드로 설정
    all_labels = []
    all_preds = []

    with torch.no_grad(): # 그래디언트 계산 비활성화
        for inputs, metas, labels in dataloader:
            inputs, metas, labels = inputs.to(device), metas.to(device), labels.to(device)
            outputs = model(inputs, metas)
            _, preds = torch.max(outputs, 1)
            
            all_labels.extend(labels.cpu().numpy())
            all_preds.extend(preds.cpu().numpy())

    # 1. Classification Report 출력 (정밀도, 재현율, f1-score)
    print("\n[Classification Report]")
    report = classification_report(all_labels, all_preds, target_names=class_names, zero_division=0)
    print(report)

    # 2. Confusion Matrix 시각화
    print("\n[Confusion Matrix]")
    cm = confusion_matrix(all_labels, all_preds)
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=class_names, yticklabels=class_names)
    plt.xlabel('Predicted Label')
    plt.ylabel('True Label')
    plt.title('Confusion Matrix')
    plt.show()


# ====================================================================
# 6. 메인 실행 블록
# ====================================================================
if __name__ == '__main__':
    data_transforms = {
        'train': transforms.Compose([
            transforms.Resize(256),
            transforms.RandomRotation(15),
            transforms.RandomResizedCrop(224, scale=(0.8, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
        'test': transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ]),
    }

    try:
        metadata_df = pd.read_csv(metadata_path)
    except FileNotFoundError:
        print(f"Warning: Metadata file not found at {metadata_path}. Please check the path.")
        metadata_df = pd.DataFrame()

    train_dataset = ScalpDataset(data_train_path, metadata_df, transform=data_transforms['train'])
    test_dataset = ScalpDataset(data_test_path, metadata_df, transform=data_transforms['test'])
    
    train_dataloader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    test_dataloader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    model = MultiInputModel(num_classes=num_classes, metadata_dim=metadata_dim).to(device)

    # 클래스 불균형을 해결하기 위한 가중치 계산
    count_class_0 = 534
    count_class_1 = 3216
    weight_for_class_0 = 1.0 / count_class_0
    weight_for_class_1 = 1.0 / count_class_1
    weights = torch.tensor([weight_for_class_0, weight_for_class_1]).to(device)
    
    criterion = nn.CrossEntropyLoss(weight=weights)
    print(f"Applying weighted loss. Weights: {weights.cpu().numpy()}")
    
    optimizer = optim.Adam(model.parameters(), lr=1e-4, weight_decay=1e-4)
    
    scheduler = ReduceLROnPlateau(optimizer, mode='min', factor=0.1, patience=3)

    trained_model = train_model(model, train_dataloader, test_dataloader, criterion, optimizer, scheduler, num_epochs, patience)
    
    print("Model training finished.")
    
    save_path = './best_scalp_model.pth'
    torch.save(trained_model.state_dict(), save_path)
    print(f"Model saved to {save_path}")
    
    # <--- 3. 학습이 끝난 최종 모델로 평가 함수 호출
    class_names_for_eval = ['Normal (0)', 'Abnormal (1)']
    evaluate_model(trained_model, test_dataloader, device, class_names_for_eval)








# ====================================================================
# 테스트 모델
# ====================================================================
import torch
import torch.nn as nn
from torchvision import transforms
from efficientnet_pytorch import EfficientNet
from PIL import Image

# ====================================================================
# 1. 학습 코드와 동일한 모델 클래스 정의
# ====================================================================
# 모델을 불러오려면, 모델의 구조(뼈대)를 먼저 알아야 함
class MultiInputModel(nn.Module):
    def __init__(self, num_classes, metadata_dim, model_name='efficientnet-b1'):
        super(MultiInputModel, self).__init__()

        self.image_model = EfficientNet.from_pretrained(model_name)
        image_feature_dim = self.image_model._fc.in_features
        self.image_model._fc = nn.Identity()

        self.metadata_model = nn.Sequential(
            nn.Linear(metadata_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(64, 32),
            nn.ReLU()
        )

        self.classifier = nn.Sequential(
            nn.Dropout(p=0.5),
            nn.Linear(image_feature_dim + 32, num_classes)
        )

    def forward(self, image_input, metadata_input):
        image_features = self.image_model(image_input)
        metadata_features = self.metadata_model(metadata_input)
        combined_features = torch.cat((image_features, metadata_features), dim=1)
        output = self.classifier(combined_features)
        return output

# ====================================================================
# 2. 설정 및 모델 불러오기
# ====================================================================
# 필요한 설정값들
num_classes = 2
metadata_dim = 5
model_path = './best_scalp_model.pth'
device = torch.device('cuda:0' if torch.cuda.is_available() else 'cpu')

# 모델 뼈대 생성
model = MultiInputModel(num_classes=num_classes, metadata_dim=metadata_dim)

# 저장된 가중치(state_dict) 불러오기
model.load_state_dict(torch.load(model_path, map_location=device))

# 모델을 device로 보내고 평가 모드로 설정
model.to(device)
model.eval()

print("Model loaded successfully!")

# ====================================================================
# 3. 예측 함수 정의
# ====================================================================
def predict_single_image(image_path, metadata, model_to_predict):
    # 테스트셋과 동일한 변환을 적용해야 함
    transform = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    # 이미지 불러오기 및 변환
    image = Image.open(image_path).convert('RGB')
    image_tensor = transform(image).unsqueeze(0) # 배치 차원(1) 추가

    # 메타데이터를 텐서로 변환
    meta_tensor = torch.tensor([metadata], dtype=torch.float)

    # 예측 (그래디언트 계산 비활성화)
    with torch.no_grad():
        inputs_image = image_tensor.to(device)
        inputs_meta = meta_tensor.to(device)
        
        outputs = model_to_predict(inputs_image, inputs_meta)
        _, preds = torch.max(outputs, 1)
    
    return preds.item()

# ====================================================================
# 4. 예측 실행
# ====================================================================
if __name__ == '__main__':
    # 예측할 이미지 경로와 메타데이터를 직접 지정해야 함
    # 1. 예측할 이미지 경로를 여기에 입력!
    image_to_predict = './path/to/your/image.jpg' # <--- 여기에 실제 이미지 경로를 넣어줘

    # 2. 예측할 이미지에 맞는 메타데이터를 리스트 형태로 입력!
    # ['성별', '나이', '샴푸사용빈도', '펌주기', '염색주기'] 순서
    example_metadata = [1.0, 30.0, 1.0, 0.0, 1.0] # <--- 예시 메타데이터

    # 라벨 번호와 실제 의미 매핑
    class_map = {0: '정상 (None)', 1: '비정상 (Abnormal)'}
    
    try:
        # 예측 함수 호출
        prediction_result = predict_single_image(image_to_predict, example_metadata, model)
        
        # 결과 출력
        predicted_label = class_map[prediction_result]
        print(f"Image: {image_to_predict}")
        print(f"Prediction Result: {predicted_label}")

    except FileNotFoundError:
        print(f"Error: The file was not found at {image_to_predict}")
        print("Please update the 'image_to_predict' variable with the correct path to your image.")