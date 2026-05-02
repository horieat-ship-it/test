import { useEffect, useRef, useState } from 'react';
import {
  FlatList,
  Keyboard,
  KeyboardAvoidingView,
  Platform,
  SafeAreaView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';

const STORAGE_KEY = '@todo_items';

export default function App() {
  const [items, setItems] = useState([]);
  const [text, setText] = useState('');
  const inputRef = useRef(null);

  useEffect(() => {
    AsyncStorage.getItem(STORAGE_KEY).then((json) => {
      if (json) setItems(JSON.parse(json));
    });
  }, []);

  useEffect(() => {
    AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  }, [items]);

  const addItem = () => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setItems((prev) => [{ id: Date.now().toString(), label: trimmed }, ...prev]);
    setText('');
    inputRef.current?.focus();
  };

  const deleteItem = (id) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  };

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={styles.container}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        <Text style={styles.title}>やりたいこと</Text>

        <TextInput
          ref={inputRef}
          style={styles.input}
          value={text}
          onChangeText={setText}
          onSubmitEditing={addItem}
          placeholder="追加する…"
          placeholderTextColor="#ccc"
          returnKeyType="done"
          autoFocus
          blurOnSubmit={false}
        />

        <FlatList
          data={items}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.list}
          keyboardShouldPersistTaps="handled"
          renderItem={({ item }) => (
            <TouchableOpacity
              style={styles.row}
              onPress={() => deleteItem(item.id)}
              activeOpacity={0.5}
            >
              <Text style={styles.circle}>○</Text>
              <Text style={styles.label}>{item.label}</Text>
            </TouchableOpacity>
          )}
        />
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#fff',
  },
  container: {
    flex: 1,
    paddingHorizontal: 28,
  },
  title: {
    fontSize: 28,
    fontWeight: '700',
    marginTop: 32,
    marginBottom: 24,
    color: '#111',
    letterSpacing: 1,
  },
  input: {
    fontSize: 18,
    paddingVertical: 14,
    borderBottomWidth: 1.5,
    borderBottomColor: '#111',
    marginBottom: 32,
    color: '#111',
  },
  list: {
    paddingBottom: 40,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 16,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#e5e5e5',
  },
  circle: {
    fontSize: 16,
    color: '#bbb',
    marginRight: 14,
  },
  label: {
    fontSize: 17,
    color: '#222',
    flex: 1,
  },
});
