//! is_type: the type name of a value whose type is only known at run time.
//!
//! Rust checks types at compile time; [`Value`] is the run-time view the spec talks about
//! (JSON-like data), with exactly one of eight type names per value.

use std::collections::BTreeMap;

/// A value whose type is decided at run time.
#[derive(Debug, Clone)]
pub enum Value {
    Number(f64),
    Str(String),
    Bool(bool),
    Function,
    Pair(Box<Value>, Box<Value>),
    List(Vec<Value>),
    Nothing,
    Object(BTreeMap<String, Value>),
}

pub fn is_type(v: &Value) -> &'static str {
    match v {
        Value::Number(_) => "number",
        Value::Str(_) => "string",
        Value::Bool(_) => "boolean",
        Value::Function => "function",
        Value::Pair(_, _) => "pair",
        Value::List(_) => "list",
        Value::Nothing => "nothing",
        Value::Object(_) => "object",
    }
}

pub fn is_number(v: &Value) -> bool {
    is_type(v) == "number"
}
pub fn is_string(v: &Value) -> bool {
    is_type(v) == "string"
}
pub fn is_bool(v: &Value) -> bool {
    is_type(v) == "boolean"
}
pub fn is_function(v: &Value) -> bool {
    is_type(v) == "function"
}
pub fn is_pair(v: &Value) -> bool {
    is_type(v) == "pair"
}
pub fn is_list(v: &Value) -> bool {
    is_type(v) == "list"
}
pub fn is_nothing_type(v: &Value) -> bool {
    is_type(v) == "nothing"
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn names() {
        assert_eq!(is_type(&Value::Number(42.0)), "number");
        assert_eq!(is_type(&Value::Str("hi".into())), "string");
        assert_eq!(is_type(&Value::Bool(true)), "boolean");
        assert_eq!(is_type(&Value::Nothing), "nothing");
        assert_eq!(
            is_type(&Value::Pair(
                Box::new(Value::Number(1.0)),
                Box::new(Value::Number(2.0))
            )),
            "pair"
        );
        assert!(is_number(&Value::Number(1.0)) && !is_number(&Value::Bool(true)));
        assert!(is_list(&Value::List(vec![])) && is_function(&Value::Function));
        assert!(is_string(&Value::Str(String::new())) && is_bool(&Value::Bool(false)));
        assert!(is_pair(&Value::Pair(
            Box::new(Value::Nothing),
            Box::new(Value::Nothing)
        )));
        assert!(is_nothing_type(&Value::Nothing));
    }

    #[test]
    fn every_value_has_one_of_eight_names() {
        let names = [
            "number", "string", "boolean", "function", "pair", "list", "nothing", "object",
        ];
        let vals = [
            Value::Number(0.0),
            Value::Str("".into()),
            Value::Bool(true),
            Value::Function,
            Value::Pair(Box::new(Value::Nothing), Box::new(Value::Nothing)),
            Value::List(vec![]),
            Value::Nothing,
            Value::Object(BTreeMap::new()),
        ];
        for v in &vals {
            assert_eq!(names.iter().filter(|n| **n == is_type(v)).count(), 1);
        }
    }
}
