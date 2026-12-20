"""Simulación educativa acotada; NO es un motor completo de políticas IAM."""
import json
policy=json.load(open("iam/lectura.json"))
resource="arn:aws:dynamodb:us-east-1:000000000000:table/cloud-productos"
for action in ["dynamodb:GetItem","dynamodb:PutItem","dynamodb:DeleteTable"]:
    allowed=any(s["Effect"]=="Allow" and action in s["Action"] and resource==s["Resource"] for s in policy["Statement"])
    print(action,"Allow" if allowed else "ImplicitDeny")
