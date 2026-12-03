# Change vocabulary

The words a catalog perspective's `picks` front matter uses: the change kinds, `structure`, and the change tags. A review describes each behaviour a change alters as one element with one kind, whether it alters a structure (a concept and its representation, a data model and its invariants, the placement of a responsibility, or a module boundary), and every tag that holds for it; a perspective is picked when an element has a kind, `structure`, or a tag its `picks` names. `~/.agents/skills/prv/bin/review_round.py` (`CHANGE_KINDS`, `CHANGE_TAGS`, `read_catalog`) refuses a catalog file whose `picks` uses a word outside these tables.

## Change kinds

| kind | what differs |
| --- | --- |
| returned_value | what a caller receives (value, type, order, count, exit code) |
| stored_data | what is written to or read from files, databases, caches, or other durable state |
| state_and_ownership | which object, process, or account owns a resource, and in what state it is left |
| failure_result | what happens when something fails: raised, logged, retried, swallowed, or turned into a default |
| resource_use | time, memory, processes, connections, or calls to other systems the code consumes |
| interface_and_name | a name, signature, option, or setting whose meaning a reader or caller relies on |
| documented_promise | what a document, docstring, message, or comment tells its reader |
| test_contract | what the tests pin and what they let through |
| external_contract | what the code assumes an external program, service, or library returns or does (a CLI's output format, a template language, an API's error) |

## Change tags

| tag | the change |
| --- | --- |
| fix | fixes a defect |
| feature | adds a capability |
| layout | adds, moves, or removes a file or module, or changes an import |
| new_unit | adds a file, function, class, public name, configuration key, or test |
| new_logic | adds a function, class, method, or algorithm whose logic is new |
| concurrency | adds or changes parallel execution, a lock, a queue, a retry, a wait, shared state, or a write in several steps |
| resource | creates or deletes a container, file, process, lock, or other temporary resource |
| trust_boundary | handles user input, files, model output, another service's response, credentials, or authentication and authorization |
| model_call | adds or changes a model call, a prompt, an output schema, or the parsing of model output |
| test_setup | adds or changes a test fixture or setup code, or a test that uses a database, container, model, or network |
| design_decision | rests on a choice among alternatives or an invariant that the code alone does not show |
| input | changes a function that receives input from its caller or from outside |
| io_or_parse | changes an external call, I/O, parsing, or exception handling |
| serialized | changes the format or name of a value that is stored or sent (a field, column, wire format, key, flag) |
| computation | adds or changes an aggregation, selection, ranking, search, or numeric routine |
| query | adds or changes a database query |
| sink | changes a place where a query, command, or path is built, or where values reach logs, responses, or other output |
| user_interface | changes a command-line argument, setting, default, output format, error message, or exit code |
| claim | claims a number, a speed, or completion |
