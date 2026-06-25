using UnityEngine;
using System; 
using System.IO; 

public class SaveFileDataWriter
{
    public string saveDataDirectoryPath = "";
    public string saveFileName = "";

    // ANTES DE NOS CRIARMOS UM NOVO SAVE FILE, DEVEMOS VERIFICAR SE UM DOS CHARACTER SLOTS JÁ EXISTE,  (MAX 10 CHARACTER SLOTS??)
    public bool CheckToSeeIfFileExists()
    {
        if (File.Exists(Path.Combine(saveDataDirectoryPath, saveFileName)))
        {
            return true;
        }
        else
        {
            return false;
        }
    }

    // USADO PARA DELETAR O CHARACTER SAVE FILE
    public void DeleteSaveFile()
    {
        File.Delete(Path.Combine(saveDataDirectoryPath, saveFileName));
    }

    // USADO PARA CRIAR UM SAVE FILE AO INICIAR UM NOVO JOGO
    public void CreateNewCharacterSaveFile(CharacterSaveData characterSaveData)
    {
        // CRIA UM PATH PARA O SAVE FILE (UM LOCAL NO PC)
        string savePath = Path.Combine(saveDataDirectoryPath, saveFileName);

        try
        {
            // CRIA UM DIRETÓRIO ONDE O  SAVE FILE VAI SER ESCRITO, SE NÃO ELE JÁ EXISTE
            Directory.CreateDirectory(Path.GetDirectoryName(savePath));
            Debug.Log("CRIANDO SAVE FILE, NO CAMINHO " + savePath);

            // SERIALIZE O C# GAME DATA OBJECT PARA UM JSON STRING
            string dataToStore = JsonUtility.ToJson(characterSaveData, true);

            // ESCREVE O ARQUIVO NO NOSSO COMPUTADOR
            using (FileStream stream = new FileStream(savePath, FileMode.Create))
            {
                using (StreamWriter fileWriter = new StreamWriter(stream))
                {
                    fileWriter.Write(dataToStore);
                }
            }
        }
        catch (Exception ex)
        {
            Debug.LogError("ERRO AO CRIAR O SAVE FILE: " + savePath + "\n" + ex.Message);
        }
    }

    // USADO PARA CARREGAR UM SAVE FILE AO CARREGAR UM JOGO EXISTENTE
    public CharacterSaveData LoadSaveFile()
    {
        CharacterSaveData characterData = null;

        // CRIA UM PATH PARA CARREGAR O ARQUIVO
        string loadPath = Path.Combine(saveDataDirectoryPath, saveFileName);

        if (File.Exists(loadPath))
        {
            try
            {
                string dataToLoad = "";

                using (FileStream stream = new FileStream(loadPath, FileMode.Open))
                {
                    using (StreamReader reader = new StreamReader(stream))
                    {
                        dataToLoad = reader.ReadToEnd();
                    }
                }

                // DESERIALIZE A DATA DO JSON STRING PARA O C# GAME DATA OBJECT
                characterData = JsonUtility.FromJson<CharacterSaveData>(dataToLoad);   
            }
            catch (Exception ex)
            {
                Debug.LogError("ERRO AO CARREGAR O SAVE FILE: " + loadPath + "\n" + ex.Message);
            }

        }

        return characterData;

    }
}
