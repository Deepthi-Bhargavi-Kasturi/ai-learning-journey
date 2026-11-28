# data and schema is passed
# if schema type is object, the. passed data should be Dict
# and schema should contain 'required' key which is an array
# required and properties together

import re


        
def validate_schema(data, schema) :
    errors = []
    _validate(data, schema, '', errors)
    return errors

def _validate(data, schema, path, errors, option_errors=[]) : 
    
    schema_type = schema.get("type") # string / number / object / arrays etc
    #print(f" ============ schema  =  {schema_type}============== ")

    if schema_type == "object" :
        if not isinstance(data, dict):
            appendError(errors, option_errors, f"{path}: expected dict, got { type(data).__name__}")
            return

        for key in schema.get("required", []):
            if key not in data:
                appendError(errors, option_errors, f"key={key}: required field missing")

        

        properties = schema.get("properties", {})
        for key, value in data.items() :
            if key in properties :
                _validate(value, properties[key], f"key={key}", errors)
            else :
                appendError(errors, option_errors, f"key={key}: Additional field in data")


    #schema["type"]     what we expect: "array"
    #data               what we received: perhaps a list, string, number, etc.
    elif schema_type == "array" :
        if not isinstance(data, list):
            appendError(errors, option_errors, f"{path}: expected list, got {type(data).__name__}")
            return 
        minItems = schema.get("minItems", 0)
        maxItems = schema.get("maxItems", float("inf"))
        if len(data) < minItems :
            appendError(errors, option_errors, f"{path}: array has {len(data)} items, minimum is {minItems}")
        if len(data) > maxItems :
            appendError(errors, option_errors, f"{path}: array has {len(data)} items, maximum is {maxItems}")

        #now basic array validation sare done, moving on to Array Items
        items_schema = schema.get("items", {})
        for i, item in enumerate(data) :
            _validate(item, items_schema, f"{path}[{i}]", errors, option_errors)

    elif schema_type == "string" :
        if not isinstance(data, str) :
            appendError(errors, option_errors, f"{path}: expected string, got {type(data).__name__}")
            return
        
        enum_values = schema.get("enum")
        #print(enum_values)
       
        if enum_values and data not in enum_values :
            appendError(errors, option_errors, f"{path}: '{data}' not in allowed values {enum_values}")

           
            
        pattern = schema.get("pattern")
        if pattern is not None and re.search(pattern, data) is None :
            appendError(errors, option_errors, f"{path}: '{data}' does not match pattern '{pattern}'")
        

    elif schema_type == "number" :
        if isinstance(data, bool) or not isinstance(data, (int, float)) :
            appendError(errors, option_errors, f"{path}: expected number, got {type(data).__name__}")
            return

        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if minimum is not None and data < minimum :
            appendError(errors, option_errors, f"{path}: {data} is less than minimum {minimum}")
        if maximum is not None and data > maximum: 
            appendError(errors, option_errors, f"{path}: {data} is greater than maximum {maximum}")

    elif schema_type == "boolean" :
        if not isinstance(data, bool):
            appendError(errors, option_errors, f"{path}: expected boolean, got {type(data).__name__}")

    elif schema_type == "integer":
        if not isinstance(data, int) or isinstance(data, bool):
            appendError(errors, option_errors, f"{path}: expected integer, got {type(data).__name__}")

    elif "oneOf" in schema :

        matches = 0
        
        for option_schema in schema["oneOf"] : 
            #option_errors = []

            _validate(data, option_schema, path, None, option_errors)

            if not option_errors:
                matches+=1

        if matches != 1:
            appendError(errors, option_errors, errors, option_errors, f"{path}: data must match exactly one oneOf schema; matched {matches}.")

    elif "anyOf" in schema :

        matches = 0

        for option_schema in schema["anyOf"]:  
            option_errors = []
            _validate(data, option_schema, path, None, option_errors)

            if not option_errors:
                matches+=1

        if not matches >= 1:
            appendError(errors, option_errors, f"{path}: data must match at least one anyOf schema; matched {matches}.")
                

            
    elif "allOf" in schema :
    
        for option_schema in schema["allOf"] :
            option_errors = []
            _validate(data, option_schema, path, option_errors)
            if option_errors:
                appendError(errors, option_errors, option_errors.last(-1))

    elif schema_type == "null":
        if data is not None:
            appendError(errors, option_errors, f"{path}: expected null, got {type(data).__name__}")

   
def appendError(errors, option_errors, ErrStr):
    if errors is None:
        option_errors.append(ErrStr)
    else:
        errors.append(ErrStr)

    
        



            


        

        
