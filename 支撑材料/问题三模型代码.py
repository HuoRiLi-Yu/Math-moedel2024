import numpy as np
import pandas as pd
import random
from scipy.optimize import linprog
import matplotlib.pyplot as plt
import seaborn as sns

# 读取数据

land_data = pd.read_excel("土块的面积数据.xlsx", sheet_name='土地块面积',header = None).values

pij = pd.read_excel("数据.xlsx", sheet_name='平均售价数据',header = None).values
oij = pd.read_excel("数据.xlsx", sheet_name='亩产量数据',header = None).values
cij = pd.read_excel("成本.xlsx", sheet_name='0',header = None).values
profit = pd.read_excel("数据.xlsx", sheet_name='利润纯数据',header = None).values
expected =1.2 * pd.read_excel('预期产量.xlsx', sheet_name='预期',header = None).values

#print(f"land_data shape: {land_data.shape}")
#print(f"pij shape: {pij.shape}")
#print(f"oij shape: {oij.shape}")
#print(f"cij shape: {cij.shape}")

# 建立模型
years = np.arange(2024, 2031)  # 7年
num_years = len(years)  # 7年
second_season = 28  # 可以种植第二季的土地块数
num_lands = len(land_data) + second_season  # 总土地块数
num_crops = len(pij)  # 作物数量
num_land_types = pij.shape[1]  # 土地类型数量


def generate_correlation_matrix(num_crops, mean, std_dev):
    correlation_matrix = np.zeros((num_crops, num_crops))
    
    for i in range(num_crops):
        for j in range(num_crops):
            if i == j:
                correlation_matrix[i, j] = 1  # 自身完全相关
            elif (0 <= i <= 4 and 0 <= j <= 4) or (5 <= i <= 15 and 5 <= j <= 15) or \
                 (16 <= i <= 18 and 16 <= j <= 18) or (19 <= i <= 36 and 19 <= j <= 36) or \
                 (37 <= i <= 40 and 37 <= j <= 40):
                # 同类作物使用均值为-0.5的正态分布
                correlation_matrix[i, j] = np.random.normal(mean, std_dev)
            else:
                correlation_matrix[i, j] = np.random.uniform(-0.2, 0.2)  # 不同类作物之间的相关性

    # 手动设置特定作物之间的正相关性
    correlation_matrix[6, 0:5] = np.random.uniform(0.4, 0.7)  # 玉米与豆类作物之间的正相关性
    correlation_matrix[0:5, 6] = np.random.uniform(0.4, 0.7)  # 反向设置
    correlation_matrix[5, 0:5] = np.random.uniform(0.4, 0.7)  # 小麦与豆类作物之间的正相关性
    correlation_matrix[0:5, 5] = np.random.uniform(0.4, 0.7)  # 反向设置
    correlation_matrix[6, 11] = np.random.uniform(0.3, 0.6)  # 玉米与南瓜的正相关性
    correlation_matrix[11, 6] = np.random.uniform(0.3, 0.6)  # 反向设置

    # 确保矩阵是对称的
    correlation_matrix = (correlation_matrix + correlation_matrix.T) / 2

    # 限制相关性在[-1, 1]范围内
    np.clip(correlation_matrix, -1, 1, out=correlation_matrix)
    
    return correlation_matrix

def build_expanded_expected(expected, num_years, correlation_matrix):
    num_crops = len(expected)
    expanded_expected = np.zeros((num_crops, num_years))
    
    for t in range(num_years):
        if t == 0:
            for i in range(num_crops):
                expanded_expected[i, t] = expected[i]
        else:
            # 生成基础随机变化
            base_changes = np.random.uniform(-0.05, 0.05, num_crops)
            
            # 对于5号和6号作物，使用更高的增长率
            base_changes[5] = random.uniform(0.05, 0.10)
            base_changes[6] = random.uniform(0.05, 0.10)
            
            # 应用相关性影响
            correlated_changes = np.dot(correlation_matrix, base_changes)
            
            # 更新expanded_expected
            for i in range(num_crops):
                change = np.clip(correlated_changes[i], -0.20, 0.20)
                expanded_expected[i, t] = expanded_expected[i, t-1] * (1 + change)
    
    return expanded_expected

# 生成相关性矩阵
mean = -0.2
std_dev = 1
correlation_matrix = generate_correlation_matrix(num_crops, mean, std_dev)

# 生成扩展的预期产量
expanded_expected = build_expanded_expected(expected, num_years, correlation_matrix)
expanded_oij = np.zeros((num_crops, 6 * 7))

for t in range(0, num_years):
    for i in range(num_crops):
        for j in range(6):
            if t == 0:
                expanded_oij[i,t * 6 + j] = oij[i, j]
            else:
                expanded_oij[i,t * 6 + j] =  expanded_oij[i,(t - 1) * 6 + j] * (1 + random.uniform(-0.1, 0.1))

expanded_cij = np.zeros((num_crops, 6 * 7))
for t in range(0, num_years):
    for i in range(num_crops):
        for j in range(6):
            if t == 0:
                expanded_cij[i,t * 6 + j] = cij[i, j]
            else:
                expanded_cij[i,t * 6 + j] =  expanded_cij[i,(t - 1) * 6 + j] * 1.05


def generate_correlation_price(num_crops, mean, std_dev):
    correlation_matrix = np.zeros((num_crops, num_crops))
    
    for i in range(num_crops):
        for j in range(num_crops):
            if i == j:
                correlation_matrix[i, j] = 1  # 自身完全相关
            elif (0 <= i <= 4 and 0 <= j <= 4) or (5 <= i <= 15 and 5 <= j <= 15) or \
                 (16 <= i <= 18 and 16 <= j <= 18) or (19 <= i <= 36 and 19 <= j <= 36) or \
                 (37 <= i <= 40 and 37 <= j <= 40):
                # 同类作物使用均值为-0.5的正态分布
                correlation_matrix[i, j] = np.random.normal(mean, std_dev)
            else:
                correlation_matrix[i, j] = np.random.uniform(-0.3, 0.3)  # 不同类作物之间的相关性

    # 手动设置特定作物之间的正相关性
    correlation_matrix[6, 0:5] = np.random.uniform(0.3, 0.6)  # 玉米与豆类作物之间的正相关性
    correlation_matrix[0:5, 6] = np.random.uniform(0.3, 0.6)  # 反向设置
    correlation_matrix[5, 0:5] = np.random.uniform(0.3, 0.6)  # 小麦与豆类作物之间的正相关性
    correlation_matrix[0:5, 5] = np.random.uniform(0.3, 0.6)  # 反向设置
    correlation_matrix[6, 11] = np.random.uniform(0.3, 0.6)  # 玉米与南瓜的正相关性
    correlation_matrix[11, 6] = np.random.uniform(0.3, 0.6)  # 反向设置

    # 确保矩阵是对称的
    correlation_matrix = (correlation_matrix + correlation_matrix.T) / 2

    # 限制相关性在[-1, 1]范围内
    np.clip(correlation_matrix, -1, 1, out=correlation_matrix)
    
    return correlation_matrix


mean = -0.2
std_dev = 0.5
correlation_matrix = generate_correlation_price(num_crops, mean, std_dev)
expanded_pij = np.zeros((num_crops, 6 * num_years))

for t in range(0, num_years):
    for j in range(6):
        base_changes = np.zeros(num_crops)
        
        for i in range(num_crops):
            if i < 16:
                base_changes[i] = 0  # 价格不变
            elif 16 <= i < 37:
                base_changes[i] = 1.05  # 增长5%
            elif i == 40:
                base_changes[i] = 0.95  # 减少5%
            else:
                base_changes[i] = 1 - random.uniform(0.01, 0.05)  # 随机减少
            
        # 应用相关性影响
        correlated_changes = np.dot(correlation_matrix, base_changes)
        
        for i in range(num_crops):
            if t == 0:
                expanded_pij[i,t * 6 + j] = pij[i, j]
                #print(pij[i, j])
            else:
                change = np.clip(correlated_changes[i], -0.20, 0.20)
                expanded_pij[i, t * 6 + j] = expanded_pij[i, (t - 1) * 6 + j] * (1 + change)
                #中添加一个限制，以确保变化量不超过20%
                #expanded_pij[i, t * 6 + j] = expanded_pij[i, (t - 1) * 6 + j] * correlated_changes[i]
                #print(expanded_pij[i,t * 6 + j])"""


# 约束条件初始化
A = []
b = []
Aeq = []
beq = []

# 决策变量
# x[i, j, t] 表示在第 t 年在第 j 块地上种植第 i 种作物的种植面积
x = np.zeros((num_crops, num_lands, num_years))  # 决策变量初始化

f = np.zeros(num_crops * num_lands * num_years)

for i in range(num_crops):  # 1-41
    for j in range(num_lands):  # 1-82
        if j >= 54:
            j_adj = j - 28  # 实际上只有54块地
        else:
            j_adj = j
        for t in range(num_years):  # 1 - 7
            idx_t = i * num_lands * num_years + j * num_years + t

            f[idx_t] = -expanded_oij[i, t * 6 + int(land_data[j_adj, 1])-1] * expanded_pij[i, t * 6 + int(land_data[j_adj, 1])-1] + expanded_cij[i, t * 6 + int(land_data[j_adj, 1])-1]

# 豆类粮食索引oij[i,int(land_data(j,1))]
beans = [0, 1, 2, 3, 4,16,17,18]  # Python索引从0开始

# 添加豆类粮食的滚动时间窗口约束
for j in range(26):  # 只针对前26块地
    for t in range(num_years - 2):  # t从0到4
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in beans:  # 只考虑豆类粮食
            idx_t = i * num_lands * num_years + j * num_years + t
            Aeq_row[idx_t] = 1
            
            idx_t1 = i * num_lands * num_years + j * num_years + (t + 1)
            Aeq_row[idx_t1] = 1
            
            idx_t2 = i * num_lands * num_years + j * num_years + (t + 2)
            Aeq_row[idx_t2] = 1
        Aeq.append(Aeq_row)
        beq.append(land_data[j-1, 2])  # 对应的地块面积

# 对于后续的土地块添加约束
for j in range(26, 54):
    for t in range(num_years - 2):
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in beans:
            idx_t = i * num_lands * num_years + j * num_years + t
            Aeq_row[idx_t] = 1
            
            idx_t1 = i * num_lands * num_years + (j + 28) * num_years + t
            Aeq_row[idx_t1] = 1
            
            idx_t2 = i * num_lands * num_years + j * num_years + (t + 1)
            Aeq_row[idx_t2] = 1
            
            idx_t3 = i * num_lands * num_years + (j + 28) * num_years + (t + 1)
            Aeq_row[idx_t3] = 1
            
            idx_t4 = i * num_lands * num_years + j * num_years + (t + 2)
            Aeq_row[idx_t4] = 1
            
            idx_t5 = i * num_lands * num_years + (j + 28) * num_years + (t + 2)
            Aeq_row[idx_t5] = 1
        Aeq.append(Aeq_row)
        beq.append(land_data[j, 2]) # 对应的地块面积

# 添加约束确保作物不会连续两年或两个季度种植在同一块地

for t in range(num_years - 1):
    for i in range(num_crops):
        for j in range(26):
            row = np.zeros(num_crops * num_lands * num_years)
            row[i * num_lands * num_years + j * num_years + t] = 1
            row[i * num_lands * num_years + j * num_years + (t + 1)] = 1
            
            A.append(row)
            b.append(land_data[j, 2])


for t in range(num_years):
    for i in range(num_crops):
        for j in range(26, 54):
            row = np.zeros(num_crops * num_lands * num_years)
            row[i * num_lands * num_years + j * num_years + t] = 1
            row[i * num_lands * num_years + (j + 28 ) * num_years + t] = 1
            A.append(row)
            b.append(land_data[j, 2])

for t in range(num_years-1):
    for i in range(num_crops):
        for j in range(26, 54):
            row = np.zeros(num_crops * num_lands * num_years)
            row[i * num_lands * num_years + (j + 28 ) * num_years + t] = 1
            row[i * num_lands * num_years + j * num_years + t + 1] = 1
            A.append(row)
            b.append(land_data[j, 2])


# 添加面积约束
# 1. 约束 x_{ijt} >=0 
for j in range(82):
    for t in range(num_years):
        for i in range(num_crops):
            row = np.zeros(num_crops * num_lands * num_years)
            row[i * num_lands * num_years + j * num_years + t] = 1  # x_{ijt} 的系数为 1
        A.append(row)
        b.append(0)  # 右侧值为 0

for t in range(num_years):
    for i in range(16):
        for j in range(26,54):
            row = np.zeros(num_crops * num_lands * num_years)
            row[i * num_lands * num_years + j * num_years + t] = 1 
            row[i * num_lands * num_years + (j+28) * num_years + t] = -1 
            A.append(row)
            b.append(0)  # 右侧值为 0

# 设定等式约束，确保每块土地的使用面积小于等于其面积
for j in range(54):  # 假设 num_lands 至少为 54
    for t in range(num_years):
        row = np.zeros(num_crops * num_lands * num_years)     
        # 对每个作物 i，设置系数为 1
        for i in range(num_crops):
            row[i * num_lands * num_years + j * num_years + t] = 1     
        # 添加约束到 A_eq 中
        A.append(row)
        # 获取第 j 块土地的面积
        land_area = land_data[j, 2]  # 根据你的数据结构获取面积
        # 右侧值为土地面积
        b.append(land_area)  # 添加土地面积到 beq 中

# 第二个季节的土地约束
for j in range(26, 54):  # 假设这段代码是针对第二个季节的
    for t in range(num_years):
        row = np.zeros(num_crops * num_lands * num_years)
        # 对每个作物 i，设置系数为 1
        for i in range(num_crops):
            row[i * num_lands * num_years + (j + 28) * num_years + t] = 1
        # 添加约束到 A_eq 中
        A.append(row)
        # 获取第 j 块土地的面积
        land_area = land_data[j, 2]  # 根据你的数据结构获取面积
        # 右侧值为土地面积
        b.append(land_area)  # 添加土地面积到 beq 中

#超出预期的部分：
# 迭代每个年份、每块土地和每种作物
for t in range(num_years):
    for i in range(num_crops):
        row = np.zeros(num_crops * num_lands * num_years)
        for j in range(num_lands):       
            # 产量约束：x_{ijt} * o_{ij} - w_{ijt} <= expected[i]
            if j >= 54:
                tempj = j - 28
            else:
                tempj = j
            
            temp_data = oij[i, int(land_data[tempj, 1])-1]#对应的亩产量
            row[i * num_lands * num_years + j * num_years + t] = temp_data  # x_{ijt} 的系数
            
            # 假设 w_{ijt} 是在后面定义的，添加到 A 中
            #row[i * num_lands * num_years + j * num_years + t] = 0  # w_{ijt} 的系数
        A.append(row)
        #print(expected[i])
        b.append(expanded_expected[i,t])  # 右侧值为预期产

#水稻的约束
for t in range(num_years):
    Aeq_row = np.zeros(num_crops * num_lands * num_years)
    for j in range(26): 
        Aeq_row[15 * num_lands * num_years + j * num_years + t] = 1
    Aeq.append(Aeq_row)
    beq.append(0)

    for j in range(34, 82): 
        Aeq_row[15 * num_lands * num_years + j * num_years + t] = 1
    Aeq.append(Aeq_row)
    beq.append(0)

#粮食的约束
grain = np.arange(0,15)
for t in range(num_years):
    for i in grain: 
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for j in range(26,54):
            Aeq_row[i * num_lands * num_years + j * num_years + t] = 1
        Aeq.append(Aeq_row)
        beq.append(0)

#萝卜+大白菜的约束
radish = np.arange(34, 37)
for t in range(num_years):
    for j in range(54):
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in radish:
            Aeq_row[i * num_lands * num_years + j * num_years + t] = 1
        Aeq.append(Aeq_row)
        beq.append(0)
for t in range(num_years):
    for j in range(54,82):
        temp = j - 28
        if land_data[temp, 1] == 4:
            continue #只能在水浇地的第二个季节种植
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in radish:
            Aeq_row[i * num_lands * num_years + j * num_years + t] = 1
        Aeq.append(Aeq_row)
        beq.append(0)

# 食用菌的约束
i_mushroom = np.arange(37, 41)  # 食用菌的索引
for t in range(num_years):
    for j in range(54):
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in i_mushroom:
            Aeq_row[i * num_lands * num_years + j * num_years + t] = 1
        Aeq.append(Aeq_row)
        beq.append(0)

for t in range(num_years):
    for j in range(54,82):
        temp = j - 28
        if land_data[temp, 1] == 5:
            continue #只能在普通大棚的第二个季节种植
        Aeq_row = np.zeros(num_crops * num_lands * num_years)
        for i in i_mushroom:
            Aeq_row[i * num_lands * num_years + j * num_years + t] = 1
        Aeq.append(Aeq_row)
        beq.append(0)

A = np.array(A)
b = np.array(b, dtype=object)
b = np.nan_to_num(b, nan=0, posinf=0, neginf=0)  # 将nan和inf替换为0

Aeq = np.array(Aeq)
beq = np.array(beq)

initial_solution = np.random.rand(num_crops, num_lands, num_years)

result = linprog(c=f, A_ub=A, b_ub=b, A_eq=Aeq, b_eq=beq, bounds=None, method='highs')

if result.success:
    print('求解成功！')
    print('最优目标函数值：', -result.fun)

    x = result.x.reshape((num_crops, num_lands, num_years))
    f_reshaped = f.reshape((num_crops, num_lands, num_years))

    sumsales = np.zeros(num_crops)
    sumcost = np.zeros(num_crops)
    sumprice = np.zeros(num_crops)


    # 创建 Excel 文件
    with pd.ExcelWriter('q3.xlsx', engine='openpyxl') as writer:
        # 按年份导出 x_{ijt}
        for t in range(num_years):
            # 转置矩阵并创建 DataFrame
            df_x = pd.DataFrame(x[:, :, t].T)  # 转置矩阵
            df_x.columns = [f'Crop_{i + 1}' for i in range(num_crops)]
            df_x.index = [f'Land_{j + 1}' for j in range(num_lands)]
            df_x.to_excel(writer, sheet_name=f'Year_{t + 1}_x', index=True)

            """            # 导出对应的利润系数 f_{ijt}
            df_f = pd.DataFrame(f_reshaped[:, :, t].T)  # 转置矩阵
            df_f.columns = [f'Crop_{i + 1}' for i in range(num_crops)]
            df_f.index = [f'Land_{j + 1}' for j in range(num_lands)]
            df_f.to_excel(writer, sheet_name=f'Year_{t + 1}_f', index=True)"""

        # 初始化每年的利润列表
    annual_profits = np.zeros(num_years)
    # 计算每年的利润
    for t in range(num_years):
        for i in range(num_crops):
            for j in range(num_lands):
                if j >= 54:
                    temp = j - 28
                else:
                    temp = j
                p = expanded_oij[i, t * 6 + int(land_data[temp, 1])-1] * expanded_pij[i, t * 6 + int(land_data[temp, 1])-1] - expanded_cij[i, t * 6 + int(land_data[temp, 1])-1]
                annual_profits[t] += x[i, j, t] * p  # 假设 profit[i, t] 是第 i 种作物在第 j 块地的每年每亩的利润

                sumsales[i] += x[i, j, t] * expanded_oij[i, t * 6 + int(land_data[temp, 1])-1]
                sumcost[i] += expanded_cij[i, t * 6 + int(land_data[temp, 1])-1]
                sumprice[i] += expanded_pij[i, t * 6 + int(land_data[temp, 1])-1]
        # 输出每年的利润
    for t in range(num_years):
        print(annual_profits[t])
    print("数据已成功导出到 q3.xlsx")

    # 计算每种作物的平均值
    average_cost = sumcost / num_years
    average_price = sumprice / num_years
    average_sales = sumsales / num_years

    # 作物类型说明
    crop_types = [
        "Legumes ",          # 豆类粮食
        "Cereals ",         # 粮食
        "Leguminous Vegetables ",  # 豆类蔬菜
        "Vegetables ",     # 蔬菜
        "Edible Fungi "    # 实用菌
    ]

    # 作物索引
    selected_indices = [
        list(range(5)),        # 第一类
        list(range(5, 16)),   # 第二类
        list(range(16, 19)),   # 第三类
        list(range(19, 37)),   # 第四类
        list(range(37, 41))    # 第五类
    ]

    for idx, indices in enumerate(selected_indices):
        # 选择对应作物类型的数据
        selected_data = pd.DataFrame({
            'Average Planting Cost': average_cost[indices],
            'Average Selling Price': average_price[indices],
            'Average Sales Volume': average_sales[indices]
        }, index=[f'Crop {i + 1}' for i in indices])
        
        # 计算相关性
        correlation_matrix = selected_data.corr()
        
        # 创建新的图形窗口
        plt.figure(figsize=(8, 6))
        sns.heatmap(correlation_matrix, annot=True, fmt=".2f", cmap='coolwarm', cbar=True, 
                    linewidths=.5, linecolor='black')  # 添加线条以增强可读性
        plt.title(f'Correlation Matrix - {crop_types[idx]}')
        
        plt.tight_layout()
        plt.show()



else:
    print('求解失败：', result.message)