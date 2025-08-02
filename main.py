import re


bnf = {}
f = open("bnf.txt")
bnf_lines = f.readlines()
for line in bnf_lines:
    bnf_parts = re.split(r"\s+::=\s+", line)
    bnf[bnf_parts[0]] = bnf_parts[1]


f = open("input.txt")
input = f.read()

#print(input_lines)
# for key, value in bnf.items():
#     print(f"{key} :== {value}")

def check_on_ors(text, condition):
    for i in range(len(condition)):
        if eval(f'"{text}" == {condition[i]}'):
            return True 

counter = 1
for line in input.split('\n'):
    for key, value in bnf.items():
        print(f"Checking {key} for {line}...")
        value_ors = value.split(" | ")
        if len(value_ors) != 1:
            if (check_on_ors(line, value_ors)):
                print(f"{counter}. {line} is {key}!")      
                continue
        # else:
        #     value_cc = value.split(" ")
        #     if len(value_cc) != 1:
        #         for i in range(len(value_cc)):
        #             for value in value_cc:
        #                 if check_on_ors(value_cc)
        #             if eval(f'"{line}" == {"".join(value_cc)}'):
        #                 print(f"{counter}. It's {key}!")  
    counter += 1