import numpy as np
import pandas as pd
import random
from scipy.optimize import linprog

# 读取数据

land_data = pd.read_excel("土块的面积数据.xlsx", sheet_name='土地块面积',header = None).values

pij = pd.read_excel("数据.xlsx", sheet_name='平均售价数据',header = None).values
oij = pd.read_excel("数据.xlsx", sheet_name='亩产量数据',header = None).values
cij = pd.read_excel("成本.xlsx", sheet_name='0',header = None).values
profit = pd.read_excel("数据.xlsx", sheet_name='利润纯数据',header = None).values
expected = 1.2 * pd.read_excel('预期产量.xlsx', sheet_name='预期',header = None).values

print(f"land_data shape: {land_data.shape}")
print(f"pij shape: {pij.shape}")
print(f"oij shape: {oij.shape}")
print(f"cij shape: {cij.shape}")

# 建立模型
years = np.arange(2024, 2031)  # 7年
num_years = len(years)  # 7年
second_season = 28  # 可以种植第二季的土地块数
num_lands = len(land_data) + second_season  # 总土地块数
num_crops = len(pij)  # 作物数量
num_land_types = pij.shape[1]  # 土地类型数量

#问题二的增加条件

# 扩展到 (41, 7) 的矩阵
expanded_expected = np.zeros((num_crops, num_years))

# 将第一列赋值为原始的预期产量
expanded_expected[:, 0] = expected.flatten()
# 计算后续年份的预期产量
for t in range(1, num_years):
    for i in range(num_crops):
        if i == 5 or i == 6:
            # 5号和6号作物的增长
            expanded_expected[i, t] = expanded_expected[i, t - 1] * (1 + random.uniform(0.05, 0.10))
        else:
            # 其他作物的预期产量波动
            expanded_expected[i, t] = expected[i, 0] * (1 + random.uniform(-0.05, 0.05))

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

expanded_pij = np.zeros((num_crops, 6 * 7))
for t in range(0, num_years):
    for j in range(6):
        for i in range(num_crops):
            if t == 0:
                expanded_pij[i,t * 6 + j] = pij[i, j]
            else:
                if i in range(16):
                    expanded_pij[i,t * 6 + j] =  expanded_pij[i,(t - 1) * 6 + j] 
                elif i in range(16,37):
                    expanded_pij[i,t * 6 + j] =  expanded_pij[i,(t - 1) * 6 + j] * 1.05
                elif i == 40:
                    expanded_pij[i,t * 6 + j] =  expanded_pij[i,(t - 1) * 6 + j] * 0.95
                else:
                    expanded_pij[i,t * 6 + j] =  expanded_pij[i,(t - 1) * 6 + j] * (1 - random.uniform(0.01, 0.05))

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
        b.append(expanded_expected[i,t])  # 右侧值为预期产量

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

Aeq = np.array(Aeq)
beq = np.array(beq)

print("Size of A:", A.shape)
print("Size of b:", b.shape)
print("Size of Aeq:", Aeq.shape)
print("Size of beq:", beq.shape)
initial_solution = np.random.rand(num_crops, num_lands, num_years)

# 或者给出一个恒定的初始解

# initial_solution = np.ones((num_crops, num_lands, num_years)) 

result = linprog(c=f, A_ub=A, b_ub=b, A_eq=Aeq, b_eq=beq, bounds=None, method='highs', x0=initial_solution.flatten())

if result.success:
    print('求解成功！')
    print('最优目标函数值：', -result.fun)  # 由于目标函数是负的，这里取负值

    # 假设 x 的形状为 (num_crops, num_lands, num_years)
    # 重塑 result.x 为三维数组
    x = result.x.reshape((num_crops, num_lands, num_years))

    # 创建一个 Excel 文件
    with pd.ExcelWriter('q2.1.xlsx', engine='openpyxl') as writer:
        # 按年份导出 x_{ijt}
        for t in range(num_years):
            # 转置矩阵并创建 DataFrame
            df_x = pd.DataFrame(x[:, :, t].T)  # 转置矩阵
            df_x.columns = [f'Crop_{i+1}' for i in range(num_crops)]  # 作物列名
            df_x.index = [f'Land_{j+1}' for j in range(num_lands)]  # 土地行名
            
            # 导出到 Excel
            df_x.to_excel(writer, sheet_name=f'Year_{t + 1}_x', index=True)
    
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
                annual_profits[t] += x[i, j, t] * (expanded_oij[i, t * 6 + int(land_data[j_adj, 1])-1] * expanded_pij[i, t * 6 + int(land_data[j_adj, 1])-1] - expanded_cij[i, t * 6 + int(land_data[j_adj, 1])-1]) # 假设 profit[i, t] 是第 i 种作物在第 j 块地的每年每亩的利润

    # 输出每年的利润
    for t in range(num_years):
        print(f"Year {t + 1} Profit: {annual_profits[t]}")

    print("数据已成功导出到 q2.1.xlsx")
else:
    print('求解失败：', result.message)