"""Tarifas FICTICIAS para practicar unidades. No es cotización de AWS."""
for label,n in [("normal",100000),("pico",1000000)]:
    request=n/1000000*0.20
    compute=n*0.2*0.25*0.000016667
    api=n/1000000*1.00
    storage=5*0.25
    subtotal=request+compute+api+storage
    print(label, "solicitudes",n,"GB-s",n*.2*.25,"subtotal",round(subtotal,4),"con 20%",round(subtotal*1.2,4))
print("Faltan logs, transferencia, operaciones de datos y otros servicios.")
