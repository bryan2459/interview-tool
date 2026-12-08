print("start")

def cal(x, y):
    return x * y

def add_person(people_list, name, age, address):
    people_list.append({
        "name": name,
        "age": age,
        "address": address
    })

total_cost = lambda price, qty: price * qty - 0.50 if qty > 10 else price * qty - 0.10 
print(cal(4,3))
print(total_cost(10,12))

people = []

count = 0
while count < 3:
    name = input("Enter your name: ")
    age = int(input("Enter your age: "))
    city = input("Enter your city:")
    print(">>>>>>>>>>>>>>>>>>>>>>>>>>>>")
    add_person(people, name,age, city)
    count += 1



for person in people:
    print(person["name"], person["age"])

print("***end***")