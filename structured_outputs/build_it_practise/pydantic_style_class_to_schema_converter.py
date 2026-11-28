#define a class
class SchemaField :

    #constructor - assigning starting values to the newly created objects
    def __init__(self, field_type, required=True, default=None, enum=None, minimum=None, maximum=None, items=None, properties=True, allowNone=False, description=None):
        self.field_type = field_type
        self.required = required
        self.default = default
        self.enum = enum
        self.minimum = minimum
        self.maximum = maximum
        self.properties = properties
        self.items = items
        self.allowNone = allowNone
        self.description = description

# creating schema object
def python_type_to_schema(field) :

    #str is type and in schema : we write type as string
    type_map = {
        str : "string",
        int : "integer",
        float : "number",
        bool : "boolean"
    }

    #initialize schema to empty object - this will be generated schema at the end
    schema = {}
    schema_anyOf = {}
    anyOf = []

    if field.field_type in type_map :
        schema["type"] = type_map[field.field_type]
        if(field.field_type == "string") and (field.enum):
            schema["enum"] = field.enum
            
    elif field.field_type == list :
        schema["type"] = "array"
        if field.items is not None :
            schema["items"] = python_type_to_schema(field.items)
        #schema["items"] = {"type": "string"} -- it is hard coded. Made changes to make it dynamic.
    elif isinstance(field.field_type, dict) :
        #schema = field.field_type 
        schema = dict(field.field_type) #makes a copy so original stays untouched
    else : #without this if any type that doesn't match above conditions passes through and schema stays {}
        raise ValueError(f"unsupported type {field.field_type}")

    if field.enum:
        schema["enum"] = field.enum
    if field.minimum is not None: 
        schema["minimum"] = field.minimum
    if field.maximum is not None: 
        schema["maximum"] = field.maximum
    if field.description is not None: 
        schema["description"] = field.description   

    if field.allowNone == True :
       anyOf.append({"type" : "null"})
       anyOf.append(schema)
       schema_anyOf["anyOf"] = anyOf
       #print(schema_anyOf)
       return schema_anyOf



    return schema

def model_to_schema(name, fields, additionalProperties = True) : 
    properties = {}
    required = []

    for field_name, field in fields.items() :
        properties[field_name] = python_type_to_schema(field)


        if field.required:
            required.append(field_name)


    return {
        "type" : "object",
        "properties" : properties,
        "required" : required,
        "additionalProperties" : True if additionalProperties == True else False
    }