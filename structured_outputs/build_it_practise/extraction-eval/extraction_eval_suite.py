
from collections import Counter, defaultdict

from pydantic_style_class_to_schema_converter import SchemaField, model_to_schema
from json_schema_validator import validate_schema


from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

import json
import re

#LLM calls
#from google import genai
#from anthropic import Anthropic


print("\n ----- Generating Schema using Pydantic ----- \n")

from pydantic import BaseModel, Field

class CurrencyEnum(str, Enum):
     Rupees = 'Rupees'
     Dollars = 'Dollars'
     Yen = 'Yen'

class WeightUnitEnum(str, Enum):
     kg = 'kg'
     g = 'g'
     ml = 'ml'

class Product(BaseModel):
        name : str = Field()
        brand : str| None  = Field(description="return the brand as it is") 
        dimensions : str | None = Field(description="return dimensions as written in the source and null if not provided.")
        original_price : float | None = Field(ge = 0, description="return an explicitly identified original, regular, list, MRP, or pre-discount price for the advertised product or selected variant.")
        listed_price : float | None = Field(ge = 0, description="return the current advertised purchase price for the product.") 
        currency : CurrencyEnum | None =  Field()
        color : list[str] | None = Field(description="Return color names in lowercase")
        weight : float | None = Field(ge = 0)
        weight_unit : WeightUnitEnum | None = Field(description="Return unit symbols. Example: if Kilograms, return kg")
        material : str| None  = Field()
        warranty_months : int | None = Field(ge = 0, description="Always return warranty in months if provided. Example: 1 year should return an integer value 12. If 'no warranty' is mentioned in the source then return 0, else if anything about warranty is not mentioned at all then return null.")
        categories : list[str] | None = Field() 
        features :  list[str] | None = Field()

schema = Product.model_json_schema()
pro_schema = json.dumps(schema, indent = 2)
print(schema)


def index_by_id(items, label):
    ids = [item["id"] for item in items]
    assert len(ids) == len(set(ids)), f"Duplicate ids in {label}"
    return {item["id"] : item for item in items}

def comparison(expected, predicted):

    exp = { x.strip().casefold() for x in expected or []}
    pred = {p.strip().casefold() for p in predicted or []}

    # if both are empty
    if not exp and not pred:
        return 1.0

    #if one is empty then return 0.0
    hit = len(exp & pred)
    if hit == 0:
        return 0.0

    hit = len(exp & pred) #length of common elements
    p, r = hit/len(pred), hit/len(exp)

    F1 = 2*p*r/(p+r)

    return F1

def generateProductSchema():
    print("\n ----- Generate Product Schema using custom code ----- \n")
    category_items_field = SchemaField(str, enum=['Headphones', "Sunscreen", "Laptop"])
    items_field = SchemaField(str)
    
    product_fields = {
        "name" : SchemaField(str, description="copied exactly as written"),
        "brand" : SchemaField(str, allowNone=True, description="return the brand as it is"),
        "dimensions" : SchemaField(str, allowNone=True, description="return dimensions as written in the source and null if not provided."),
        "original_price" : SchemaField(float, minimum = 0, allowNone=True, description="return an explicitly identified original, regular, list, MRP, or pre-discount price for the advertised product or selected variant."),
        "listed_price" : SchemaField(float, minimum = 0, allowNone=True, required=True, description="return the current advertised purchase price for the product."),
        "currency" : SchemaField(str, enum=['Rupees', "Dollars", "Yen"],  allowNone=True),
        "color" : SchemaField(list, items=items_field, allowNone=True, description="Return color names in lowercase and only the colors the product is offered in, otherwise null"),
        "weight" : SchemaField(float, minimum = 0, allowNone=True),
        "weight_unit" : SchemaField(str, enum=['kg', "g", "ml"], allowNone=True, description="Return unit symbols. Example: if Kilograms, return kg"),
        "material" : SchemaField(str, allowNone=True),
        "warranty_months" : SchemaField(int, minimum = 0, allowNone=True, description="Always return warranty in months if provided. Example: 1 year should return an integer value 12. If 'no warranty' is mentioned in the source then return 0, else if anything about warranty is not mentioned at all then return null."),
        "categories" : SchemaField(list, allowNone=True, items = category_items_field), 
        "features" :  SchemaField(list, items=items_field, allowNone=True, description="Return each distinct feature as a separate short phrase (about 2-8 words), copied from the description. One idea per item. Leave out seller, shipping, and return information.")
    }
    
    generated_product_schema = model_to_schema("Product_Information", product_fields, additionalProperties = False)
    product_schema = json.dumps(generated_product_schema, indent = 2)
    return generated_product_schema


def testTypeCompliance(predictionExp, generated_product_schema, testId, violationsByField, compliantPredictions):

    print(f"----- Type Compliance -----")
    print(f"="*120)
    nonCompliant = ''
    errors = validate_schema(predictionExp, generated_product_schema)

    if errors and len(errors) > 0:
        print(f" Schema Validation errors -- {errors}")
        for field in {re.findall(r"key=([A-Za-z_]+):", err)[0] for err in errors}:
            violationsByField[field] = violationsByField.get(field, 0) + 1
        # for err in errors:
        #     match = re.findall(r"key=([a-z_]+):.+", err)
        #     vfCnt+=1
        #     violationsByField[match[0]] = vfCnt
        nonCompliant = testId
    else:
        print("No Type Compliance Issue")
        compliantPredictions += 1
        print(" ")

    return {
        "Violations By Field" : violationsByField,
        "Non Compliant" : nonCompliant,
        "Compliant Predictions" : compliantPredictions

    }


def testFieldLevelAccuracy(testExp, testId, predictionExp, overallResult):
    print(f"----- Field Level Accuracy and exact match {testId}-----")
    #How may fields were right out of total
    count = 0
    actual = []
    # exactMatchRes = 0
    for key in testExp:
        # fieldLvlMatchExp.append(True)
        result = False

        # if key not in predictionExp:
        #     raise ValueError(f"Missing 'expected' key {key} in prediction {predictionExp}")
                     

        if key not in predictionExp:
            res = 0.0
            print(f"Missing 'prediction' key {key} in prediction {predictionExp}")
        elif isinstance(predictionExp.get(key),list):
            res = comparison(testExp.get(key), predictionExp.get(key))
        else:
            res = 1.0 if testExp.get(key) == predictionExp.get(key) else 0.0
            

        # if not res:
        #     print(f" for {key} exp: {testExp.get(key)} actual: {predictionExp.get(key,'MISSING')}")
        # elif res >= 1:
        #     count += 1

        if res < 1:
            print(f" for {key} exp: {testExp.get(key)} actual: {predictionExp.get(key,'MISSING')} (score:{res:.2f})")
        else:
            count += 1
        

        actual.append(res)

        if overallResult.get(key, None) == None:
            overallResult[key] = [res]
        else:
            overallResult.get(key).append(res)
        
    #exactMatchRes = accuracy_score(fieldLvlMatchExp, actual)
    exactMatchRes = sum(actual)/len(actual)
    print(f"{'Product ID':<45} : {"Field accuracy":<25} {"Perfect Records":<25} {"Exact Match":<5}")
    print(f"="*120)
    exactMatchResPer = f"{exactMatchRes:.2%}"
    exactMatchBool = not (exactMatchRes < 1)
    print(f"{testId:<45} : {exactMatchResPer:<25} {count}/{len(actual):<25} {exactMatchBool}")
    return exactMatchBool


    

def run_eval():

    fieldLvlMatchExp = []
    overallResult = {}

    #Schema generation
    generated_product_schema = generateProductSchema()
    print(generated_product_schema)


    script_folder = Path(__file__).parent
    print(f"Current Script Folder {script_folder}")

    predictions = script_folder / "predictions.json"
    tests = script_folder / "test_cases.json"

    predictionsObj = json.loads(predictions.read_text())
    testsObj = json.loads(tests.read_text())
   
    exactMatchCnt = 0
    violationsByField = {}
    nonCompliant = []
    compliantPredictions = 0
    expected = []

    precitionsDict = index_by_id(predictionsObj, "Precitions")
    testsDict = index_by_id(testsObj, "Tests")

    #Test Data JSON Mismatched
    extra = set(precitionsDict) - set(testsDict)
    if extra:
        print(f"Warning: predictions with no test case {sorted(extra)}")

    for case_id, case in testsDict.items():

        #print(f"Entry {case_id}: {case}")

        pred = precitionsDict.get(case_id)
        # if pred is None:
        #     raise ValueError(f"Expected Entry is not available in the Preditions")
        if pred is None:
            print(f"No prediction for {case_id}: counting all fields as wrong")
            #An empty predictionExp makes every field wrong automatically
            predictionExp = {}
        else:
            predictionExp = pred.get('prediction') or {}

        
        expected.append(True)
                
        testExp = case.get('expected')
        testId = case.get("id")

        print(" ")
        complianceResult = testTypeCompliance(predictionExp, generated_product_schema, testId, violationsByField, compliantPredictions)
        violationsByField = complianceResult.get("Violations By Field")
        if complianceResult.get("Non Compliant"):
            nonCompliant.append(complianceResult.get("Non Compliant")) 
        compliantPredictions = complianceResult.get("Compliant Predictions")


        exactMatchCnt += 1 if testFieldLevelAccuracy(testExp,testId, predictionExp, overallResult) == True else 0
        print("dsjfhsdjgfjsdgf")
        print(overallResult)

        #confidence-score



    print(f"="*80)
    print(f"Compliance Report")
    print(f"Overall Exact Match: {exactMatchCnt}/{len(testsDict)}")


    print(f"Compliant Predictions: {compliantPredictions}/{len(testsDict)}")  
    print(f"non-compliant: {nonCompliant}")   
    print(f"Violations By Field: {violationsByField}")    
    print("\n ----- Overall for all the Products -----")


                    
   #print(overallResult)
    fieldsHardToExtract = {}
   
    print(f"="*80)
    print(f"{'Key':<45} : {"Score"}")
    print(f"="*80)
    for item in overallResult:
        #result = accuracy_score(expected, overallResult.get(item))
        result = sum(overallResult.get(item))/len(overallResult.get(item))
        # if result == 0.0:
        #     fieldsHardToExtract.append(item)

        fieldsHardToExtract[item] = result
       

        print(f"{item:<45} : {result}")
    #print(fieldsHardToExtract)
    hardToExtractFields = dict(sorted(fieldsHardToExtract.items(), key = lambda item: item[1]))
    print(hardToExtractFields)

    print(" ")
    print(f"Fields that are hard to extract are {list(hardToExtractFields.keys())[:3]}")
    

#Pydantic model implementation
def extraction_pipeline():

    #print("\n ----- Make a call to LLM via API ----- \n")
    load_dotenv()
    

    # products = [
    #     "The Bose NEW QuietComfort Wireless Noise Cancelling Headphones sold by TechMart, are premium over-ear Bluetooth headphones featuring legendary active noise cancellation that lets you switch between Quiet Mode (full ANC) and Aware Mode (ambient sound). They deliver high-fidelity audio with an adjustable EQ for personalised bass, mid-range, and treble control, backed by up to 24 hours of battery life and a quick 15-minute charge that adds 2.5 hours of playback. Weighing just 238 g with shipping weight 300 g, they come with plush earcup cushions and a padded headband for all-day comfort, Bluetooth 5.0 with a 10-metre range, and multi-device connectivity — available in seven colours including Black, White, and Petal Pink. It comes with one year warranty. Returns accepted for 30 days. It is priced originally ₹1,999, now ₹1,499.",
    #     "The Apple 2026 MacBook Neo 13″ is a sleek, lightweight laptop powered by the A18 Pro chip built for AI and Apple Intelligence, packed into a durable aluminium body available in four vibrant colours — Silver, Blush, Citrus, and Indigo. It features a stunning 33.02 cm (13″) Liquid Retina display with a 2408×1506 resolution, up to 500 nits of brightness, and support for a billion colours, paired with 8GB DDR5 unified memory, 256GB SSD storage, and a 1080p FaceTime HD camera. Weighing just 1.22 kg and offering up to 16 hours of battery life, it's designed for students and everyday users who need all-day performance without compromise. Black laptop. Also available in silver.",
    #     "The ISDIN Fotoprotector Fusion Water Magic Color SPF 50 is a next-generation tinted facial sunscreen from the Spanish skincare brand ISDIN, designed for those who want sun protection and a natural, radiant finish in a single step. Formulated with an ultralight, water-based texture, it absorbs instantly into the skin without leaving any greasy residue — making it ideal for everyday use, even on oily or acne-prone skin. With SPF 50 and PA++++ broad-spectrum protection, it shields against both UVA and UVB rays to prevent sunburn, dark spots, hyperpigmentation, and premature ageing. The formula is enriched with Hyaluronic Acid for deep, lasting hydration and features a universal medium tint that blurs imperfections and evens out the skin tone for a healthy 'no-makeup' look. It is oil-free, non-comedogenic, hypoallergenic, and fragrance-free, with Safe-Eye Tech that ensures no stinging around the eyes — making it suitable for all skin types, including sensitive skin. Weighing just 52 g and available in a 50 ml tube, it's a travel-friendly everyday essential that beautifully replaces both your moisturiser and foundation."
    # ]

    run_eval()
    #response = ''
    #for product in products:
        
        #extract_with_retry(product, schema, 1)

        #GEMINI API CALL
        #client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        # interaction = client.interactions.create(   
        #     model="gemini-3.8-flash",
        #     input=product,
        #     response_format={
        #         "type": "text",
        #         "mime_type": "application/json",
        #         "schema" : Product.model_json_schema()
        #     }
        # )
    
        # extracted_product = Product.model_validate_json(interaction.output_text)
        # print(extracted_product) #Prints schema definition
        # print(json.dumps(interaction.output_text, indent=2))

        #CLAUDE API CALL
        # print("Key loaded:", bool(os.getenv("ANTHROPIC_API_KEY")))
        # client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

        # response = client.messages.parse(
        #      model="claude-opus-5-5",
        #      max_tokens=2048,
        #      messages=[
        #           {
        #                "role" : "user",
        #                "content" : "Extract product details from:\n" + product,
        #           }
        #     ],
        #     output_format=Product
        # )

        # extracted_product = response.parsed_output
        # print(extracted_product)

        # OpenAI 

        # client = OpenAI(
        #     base_url = "https://integrate.api.nvidia.com/v1",
        #     api_key = os.environ["OPENAI_API_KEY"]"
        # )

        # response = client.responses.create(
        #     model="openai/gpt-oss-20b",
        #     input="Which number is larger, 9.11 or 9.8?",
        #     max_output_tokens=4096,
        #     top_p=1,
        #     temperature=1,
        #     stream=False
        # )

        # print(response)

def calculateConfidenceScore():

    #fetching current folder
    script_folder = Path(__file__).parent
    print(f"Current Folder {script_folder}")

    #load all 3 predictions
    predictionFilesFolder = script_folder / "predictions"
    testDataFolder = script_folder / "test_cases.json"
    testsObj = json.loads(testDataFolder.read_text())

    testsDict = index_by_id(testsObj, "Tests")

    
    count = 1

    confidence_scores = defaultdict(dict)
    for pred_file_path in predictionFilesFolder.iterdir():
        grouped_keys = defaultdict(list)
        print(f" {count} EXTRACTION")
        count+=1

        extract_consistency = {}

        predDataObj = json.loads(pred_file_path.read_text())
        #print(predDataObj[0])
        
        
        for case in predDataObj:
            pred = case.get('prediction')
            print(f"LOG case in predDataObj for: {pred} id: {case.get("id")}")


            for key, value in pred.items():
                print(f"{key}: {value}")
                val = ''
                if value is not None and type(value) == str:
                    val = value.strip().lower()
                val = value
                grouped_keys[key].append(val)
            
        confidence_score = defaultdict(int)
        for key, items in grouped_keys.items():
        
            #print(f"LOG for grouped_keys: {items}")
          
        
            if type(items[0]) is list:
               
                # sets = [{item  for item in eachListItem} for eachListItem in items]
                # print(sets)
                # common_to_all = set.intersection(*sets)
                # all_unique = set.union(*sets)
                # print(common_to_all)
                # print(all_unique)
                # confidence_score[key] = confidence_score[key]  + round(len(common_to_all)/len(all_unique),2)
                data = [tuple(sorted(eachListItem)) for eachListItem in items]
                #print(data)
                bestVal, count = Counter(data).most_common(1)[0]
                #print(bestVal)
                #print(count)
                confidence_score[key] = confidence_score[key] + round(count/3, 2)
                continue
            #print(Counter(items).most_common(1))
            best_val, count = Counter(items).most_common(1)[0]
            #print(best_val)
            confidence_score[key] = confidence_score[key] + round(count/3, 2)
        #print(confidence_score)
        caseId = case.get("id")
        confidence_scores[caseId] = confidence_score

    print("Confidence Scores:::")
    print(confidence_scores)

    #flag for review
    # forReview = defaultdict(int)
    # for key, value in confidence_scores.items():
    #     print(f"Product {key}")

    #     for key2, val2 in value.items():
    #         if val2 < 0.5:





        


            

        # for case_id, case in testsDict.items():
        #     print(f"{case_id} {case}")
        #     testDataObj = case.get('expected')
        #     predObj = precitionsDict.get(case_id)
        #     predData = predObj.get('prediction')
        #     print("dsjfhgsjhdgfhsjdgfhj")
        #     print(predData)

        #     for key in testDataObj:
            
        #         if key not in predData:
        #             res = 0.0
        #             print(f"Missing 'prediction' key {key} in prediction {predData}")
        #         # elif isinstance(predData.get(key),list):
        #         #     res = comparison(testDataObj.get(key), predData.get(key))
        #         else:
        #             res = 1.0 if testDataObj.get(key) == predData.get(key) else 0.0

        #         if extract_consistency.get(key, None) is None:
        #             extract_consistency[key] = res
        #         else:
        #             tmp = extract_consistency[key]
        #             extract_consistency[key] = tmp + res

        #     print("kjghfdijghdkjfhg")
        #     print(extract_consistency)








            



        
if __name__ == "__main__":
    extraction_pipeline()
    calculateConfidenceScore()






